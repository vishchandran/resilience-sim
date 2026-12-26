from dataclasses import replace

import pytest

from application.infrastructure.database import (
    DatabaseConfigurationError,
    DatabaseSettings,
)


@pytest.fixture
def settings():
    return DatabaseSettings(
        host="ledger-db",
        port=5432,
        database="ledger",
        username="ledger_app",
        password="synthetic-test-value",
        ssl_root_cert="/test/ca.pem",
    )


def test_password_not_in_repr(settings):
    assert settings.password not in repr(settings)


def test_tls_hostname_verification(settings):
    args = settings.connection_arguments()

    assert args["sslmode"] == "verify-full"
    assert args["sslrootcert"] == "/test/ca.pem"


def test_read_only_transaction_default(settings):
    args = settings.connection_arguments()

    assert "default_transaction_read_only=on" in args["options"]


def test_statement_timeout(settings):
    args = settings.connection_arguments()

    assert "statement_timeout=3000" in args["options"]


def test_connection_timeout(settings):
    assert settings.connection_arguments()["connect_timeout"] == 3


def test_bounded_pool(settings):
    args = settings.pool_arguments()

    assert args["pool_size"] == 2
    assert args["max_overflow"] == 0
    assert args["pool_timeout"] == 2


def test_pool_connection_validation(settings):
    assert settings.pool_arguments()["pool_pre_ping"] is True


def test_pool_transaction_cleanup(settings):
    assert (
        settings.pool_arguments()["pool_reset_on_return"]
        == "rollback"
    )


def test_repeatable_read(settings):
    assert (
        settings.pool_arguments()["isolation_level"]
        == "REPEATABLE READ"
    )


def test_sensitive_parameter_logging_disabled(settings):
    args = settings.pool_arguments()

    assert args["echo"] is False
    assert args["hide_parameters"] is True


@pytest.mark.parametrize(
    "field",
    [
        "host",
        "database",
        "username",
        "password",
        "ssl_root_cert",
    ],
)
def test_required_configuration(settings, field):
    with pytest.raises(DatabaseConfigurationError):
        replace(settings, **{field: ""})


@pytest.mark.parametrize(
    "port",
    [0, -1, 65536, True, "5432"],
)
def test_invalid_port(settings, port):
    with pytest.raises(DatabaseConfigurationError):
        replace(settings, port=port)


@pytest.mark.parametrize(
    "username",
    ["postgres", "root", "admin", "POSTGRES"],
)
def test_privileged_identity_rejected(settings, username):
    with pytest.raises(DatabaseConfigurationError):
        replace(settings, username=username)


@pytest.mark.parametrize(
    "field,value",
    [
        ("pool_size", 0),
        ("pool_size", 5),
        ("pool_size", True),
        ("pool_timeout_seconds", 0),
        ("pool_timeout_seconds", 11),
        ("connect_timeout_seconds", 0),
        ("connect_timeout_seconds", 11),
        ("statement_timeout_ms", 99),
        ("statement_timeout_ms", 10001),
    ],
)
def test_invalid_resource_bounds(settings, field, value):
    with pytest.raises(DatabaseConfigurationError):
        replace(settings, **{field: value})


@pytest.mark.parametrize(
    "overrides",
    [
        {"ssl_cert": "/test/client.pem"},
        {"ssl_key": "/test/client.key"},
    ],
)
def test_incomplete_client_tls_pair(settings, overrides):
    with pytest.raises(DatabaseConfigurationError):
        replace(settings, **overrides)


def test_client_tls_configuration(settings):
    configured = replace(
        settings,
        ssl_cert="/test/client.pem",
        ssl_key="/test/client.key",
    )

    args = configured.connection_arguments()

    assert args["sslcert"] == "/test/client.pem"
    assert args["sslkey"] == "/test/client.key"


def test_missing_tls_files_rejected(settings, tmp_path):
    configured = replace(
        settings,
        ssl_root_cert=str(tmp_path / "missing.pem"),
    )

    with pytest.raises(DatabaseConfigurationError):
        configured.validate_tls_files()


def test_tls_file_presence(settings, tmp_path):
    ca = tmp_path / "ca.pem"
    ca.write_text("synthetic file presence test")

    configured = replace(
        settings,
        ssl_root_cert=str(ca),
    )

    configured.validate_tls_files()
