import base64
import secrets

from pathlib import Path

import pytest

from application.configuration import (
    ConfigurationError,
    RuntimeSettings,
)

from application.infrastructure.transport import JWKSFetcher


@pytest.fixture
def environment(tmp_path, monkeypatch):
    # Isolate configuration parsing from certificate
    # provisioning. Actual TLS is tested separately.
    monkeypatch.setattr(
        "application.configuration.JWKSFetcher",
        lambda origin, ca_file: None,
    )

    password = tmp_path / "password"
    password.write_text("synthetic-test-password\n")

    key = tmp_path / "cursor-key"
    key.write_bytes(
        base64.b64encode(secrets.token_bytes(32))
    )

    ca = tmp_path / "ca.crt"
    ca.write_text("synthetic-certificate-fixture")

    return {
        "LEDGER_DB_HOST": "ledger-db.test",
        "LEDGER_DB_NAME": "ledger",
        "LEDGER_DB_USERNAME": "ledger_app",
        "LEDGER_DB_PASSWORD_FILE": str(password),
        "LEDGER_DB_CA_FILE": str(ca),
        "LEDGER_JWKS_ORIGIN": "https://ciam.test",
        "LEDGER_JWKS_CA_FILE": str(ca),
        "LEDGER_CURSOR_KEY_FILE": str(key),
    }


def test_valid_configuration(environment):
    settings = RuntimeSettings.from_environment(
        environment
    )

    assert settings.database.host == "ledger-db.test"
    assert settings.database.username == "ledger_app"
    assert settings.database.port == 5432
    assert settings.database.pool_size == 2
    assert settings.database.pool_timeout_seconds == 2
    assert settings.database.connect_timeout_seconds == 3
    assert settings.database.statement_timeout_ms == 3000

    assert settings.jwks_origin == "https://ciam.test"
    assert len(settings.cursor_key) == 32


def test_secret_values_excluded_from_repr(environment):
    settings = RuntimeSettings.from_environment(
        environment
    )

    assert settings.database.password not in repr(settings)
    assert repr(settings.cursor_key) not in repr(settings)


def test_replicas_use_same_cursor_key(environment):
    first = RuntimeSettings.from_environment(environment)
    second = RuntimeSettings.from_environment(environment)

    assert first.cursor_key == second.cursor_key


@pytest.mark.parametrize(
    "name",
    [
        "LEDGER_DB_HOST",
        "LEDGER_DB_NAME",
        "LEDGER_DB_USERNAME",
        "LEDGER_DB_PASSWORD_FILE",
        "LEDGER_DB_CA_FILE",
        "LEDGER_JWKS_ORIGIN",
        "LEDGER_JWKS_CA_FILE",
        "LEDGER_CURSOR_KEY_FILE",
    ],
)
def test_required_configuration(environment, name):
    del environment[name]

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "name",
    [
        "LEDGER_DB_PASSWORD_FILE",
        "LEDGER_CURSOR_KEY_FILE",
        "LEDGER_DB_CA_FILE",
        "LEDGER_JWKS_CA_FILE",
    ],
)
def test_missing_file(environment, name, tmp_path):
    environment[name] = str(tmp_path / "missing")

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "value",
    [
        b"",
        b"invalid-base64!",
        base64.b64encode(b"x" * 16),
        base64.b64encode(b"x" * 64),
        b"x" * 4097,
    ],
)
def test_invalid_cursor_key(environment, value):
    Path(
        environment["LEDGER_CURSOR_KEY_FILE"]
    ).write_bytes(value)

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "value",
    [b"", b"\x00", b"\xff", b"x" * 4097],
)
def test_invalid_password(environment, value):
    Path(
        environment["LEDGER_DB_PASSWORD_FILE"]
    ).write_bytes(value)

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "name,value",
    [
        ("LEDGER_DB_PORT", "abc"),
        ("LEDGER_DB_PORT", "0"),
        ("LEDGER_DB_PORT", "65536"),
        ("LEDGER_DB_POOL_SIZE", "0"),
        ("LEDGER_DB_POOL_SIZE", "5"),
        ("LEDGER_DB_POOL_SIZE", "-1"),
        ("LEDGER_DB_POOL_TIMEOUT", "abc"),
        ("LEDGER_DB_CONNECT_TIMEOUT", "abc"),
        ("LEDGER_DB_STATEMENT_TIMEOUT", "abc"),
    ],
)
def test_invalid_numeric_configuration(
    environment, name, value
):
    environment[name] = value

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "username",
    ["postgres", "root", "admin"],
)
def test_privileged_database_username_rejected(
    environment, username
):
    environment["LEDGER_DB_USERNAME"] = username

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


def test_incomplete_database_client_certificate(
    environment,
):
    environment["LEDGER_DB_CLIENT_CERT_FILE"] = (
        environment["LEDGER_DB_CA_FILE"]
    )

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "origin",
    [
        "http://ciam.test",
        "https://ciam.test/unapproved-path",
        "https://ciam.test?query=1",
        "https://user:password@ciam.test",
    ],
)
def test_invalid_jwks_origin(
    environment, monkeypatch, origin
):
    monkeypatch.setattr(
        "application.configuration.JWKSFetcher",
        JWKSFetcher,
    )

    environment["LEDGER_JWKS_ORIGIN"] = origin

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


def test_plaintext_environment_password_not_accepted(
    environment,
):
    del environment["LEDGER_DB_PASSWORD_FILE"]

    environment["LEDGER_DB_PASSWORD"] = (
        "synthetic-test-password"
    )

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


def test_plaintext_environment_cursor_key_not_accepted(
    environment,
):
    del environment["LEDGER_CURSOR_KEY_FILE"]

    environment["LEDGER_CURSOR_KEY"] = (
        base64.b64encode(
            secrets.token_bytes(32)
        ).decode()
    )

    with pytest.raises(ConfigurationError):
        RuntimeSettings.from_environment(environment)


@pytest.mark.parametrize(
    "name",
    [
        "LEDGER_DB_CA_FILE",
        "LEDGER_JWKS_CA_FILE",
        "LEDGER_DB_CLIENT_CERT_FILE",
        "LEDGER_DB_CLIENT_KEY_FILE",
    ],
)
@pytest.mark.parametrize(
    "condition",
    ["missing", "directory", "empty"],
)
def test_certificate_file_availability(
    environment, tmp_path, name, condition
):
    if name in (
        "LEDGER_DB_CLIENT_CERT_FILE",
        "LEDGER_DB_CLIENT_KEY_FILE",
    ):
        environment["LEDGER_DB_CLIENT_CERT_FILE"] = (
            environment["LEDGER_DB_CA_FILE"]
        )

        environment["LEDGER_DB_CLIENT_KEY_FILE"] = (
            environment["LEDGER_DB_CA_FILE"]
        )

    candidate = tmp_path / "invalid-certificate"

    if condition == "directory":
        candidate.mkdir()

    elif condition == "empty":
        candidate.touch()

    environment[name] = str(candidate)

    with pytest.raises(
        ConfigurationError,
        match="Certificate file unavailable",
    ):
        RuntimeSettings.from_environment(environment)


def test_optional_certificate_pair_absent(environment):
    settings = RuntimeSettings.from_environment(
        environment
    )

    assert settings.database.ssl_cert == ""
    assert settings.database.ssl_key == ""


def test_optional_certificate_pair_present(environment):
    environment["LEDGER_DB_CLIENT_CERT_FILE"] = (
        environment["LEDGER_DB_CA_FILE"]
    )

    environment["LEDGER_DB_CLIENT_KEY_FILE"] = (
        environment["LEDGER_DB_CA_FILE"]
    )

    settings = RuntimeSettings.from_environment(
        environment
    )

    assert settings.database.ssl_cert
    assert settings.database.ssl_key
