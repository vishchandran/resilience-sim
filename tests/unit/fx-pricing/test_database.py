from pathlib import Path

import pytest

from application.infrastructure.database import (
    connection_arguments,
)


@pytest.fixture
def environment(tmp_path):
    password = tmp_path / "db-password"
    password.write_text("synthetic-qualification-value\n")

    ca = tmp_path / "ca.crt"
    ca.write_text("synthetic CA fixture")

    return {
        "FX_PRICING_DB_HOST": "fx-db",
        "FX_PRICING_DB_PORT": "5432",
        "FX_PRICING_DB_NAME": "fx",
        "FX_PRICING_DB_USERNAME": "fx_pricing_app",
        "FX_PRICING_DB_PASSWORD_FILE": str(password),
        "FX_PRICING_DB_CA_FILE": str(ca),
    }


def test_verified_database_connection(environment):
    arguments = connection_arguments(environment)

    assert arguments["host"] == "fx-db"
    assert arguments["port"] == 5432
    assert arguments["dbname"] == "fx"
    assert arguments["user"] == "fx_pricing_app"
    assert arguments["sslmode"] == "verify-full"
    assert arguments["connect_timeout"] == 3
    assert arguments["sslrootcert"] == (
        environment["FX_PRICING_DB_CA_FILE"]
    )


def test_bounded_database_operations(environment):
    arguments = connection_arguments(environment)

    assert "statement_timeout=3000" in arguments["options"]
    assert "lock_timeout=2000" in arguments["options"]
    assert "idle_in_transaction_session_timeout=5000" in (
        arguments["options"]
    )


@pytest.mark.parametrize(
    "username",
    ["postgres", "resilience", "compliance_app", "fraud_risk_app"],
)
def test_reject_other_database_roles(environment, username):
    environment["FX_PRICING_DB_USERNAME"] = username

    with pytest.raises(ValueError):
        connection_arguments(environment)


@pytest.mark.parametrize("port", ["0", "65536", "invalid"])
def test_invalid_database_port(environment, port):
    environment["FX_PRICING_DB_PORT"] = port

    with pytest.raises(ValueError):
        connection_arguments(environment)


def test_missing_password_file(environment):
    environment["FX_PRICING_DB_PASSWORD_FILE"] += ".missing"

    with pytest.raises((ValueError, OSError)):
        connection_arguments(environment)


def test_empty_password_file(environment):
    Path(
        environment["FX_PRICING_DB_PASSWORD_FILE"]
    ).write_text("")

    with pytest.raises(ValueError):
        connection_arguments(environment)


def test_missing_database_ca(environment):
    del environment["FX_PRICING_DB_CA_FILE"]

    with pytest.raises(ValueError):
        connection_arguments(environment)


def test_incomplete_client_certificate_pair(environment):
    environment["FX_PRICING_DB_CLIENT_CERT_FILE"] = (
        environment["FX_PRICING_DB_CA_FILE"]
    )

    with pytest.raises(ValueError):
        connection_arguments(environment)
