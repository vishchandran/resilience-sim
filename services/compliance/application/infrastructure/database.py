"""Write-capable, bounded Compliance database connectivity."""

import os
from pathlib import Path


def required(environment, name):
    value = environment.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing configuration: {name}")
    return value


def required_file(environment, name):
    path = Path(required(environment, name))
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Required file unavailable: {name}")
    return path


def connection_arguments(environment=None):
    env = os.environ if environment is None else environment

    username = required(env, "COMPLIANCE_DB_USERNAME")
    if username != "compliance_app":
        raise ValueError("Restricted Compliance identity required")

    secret = required_file(env, "COMPLIANCE_DB_PASSWORD_FILE")

    with secret.open("rb") as stream:
        password = stream.read(4097)

    if len(password) > 4096:
        raise ValueError("Database secret exceeds size limit")

    password = password.decode("utf-8").rstrip("\r\n")
    if not password or "\x00" in password:
        raise ValueError("Invalid database secret")

    port = int(env.get("COMPLIANCE_DB_PORT", "5432"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid database port")

    arguments = {
        "host": required(env, "COMPLIANCE_DB_HOST"),
        "port": port,
        "dbname": required(env, "COMPLIANCE_DB_NAME"),
        "user": username,
        "password": password,
        "sslmode": "verify-full",
        "sslrootcert": str(required_file(
            env, "COMPLIANCE_DB_CA_FILE"
        )),
        "connect_timeout": 3,
        "options": (
            "-c statement_timeout=3000 "
            "-c lock_timeout=2000 "
            "-c idle_in_transaction_session_timeout=5000 "
            "-c default_transaction_isolation=read\\ committed"
        ),
    }

    cert = env.get("COMPLIANCE_DB_CLIENT_CERT_FILE")
    key = env.get("COMPLIANCE_DB_CLIENT_KEY_FILE")

    if bool(cert) != bool(key):
        raise ValueError("Client certificate and key must be paired")

    if cert:
        arguments["sslcert"] = str(required_file(
            env, "COMPLIANCE_DB_CLIENT_CERT_FILE"
        ))
        arguments["sslkey"] = str(required_file(
            env, "COMPLIANCE_DB_CLIENT_KEY_FILE"
        ))

    return arguments


def connect(environment=None):
    import psycopg

    return psycopg.connect(
        **connection_arguments(environment)
    )
