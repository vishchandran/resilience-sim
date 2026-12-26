"""Explicit, secret-file-based ledger runtime configuration."""

import base64
import binascii
import os
import re

from dataclasses import dataclass, field
from pathlib import Path

from .infrastructure.database import DatabaseSettings
from .infrastructure.transport import JWKSFetcher


class ConfigurationError(ValueError):
    """Invalid or incomplete runtime configuration."""


def required(environment, name):
    value = environment.get(name)

    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError(
            f"Missing required configuration: {name}"
        )

    return value


def integer(environment, name, default):
    value = environment.get(name, str(default))

    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[0-9]{1,8}", value)
    ):
        raise ConfigurationError(
            f"Invalid numeric configuration: {name}"
        )

    return int(value)


def read_secret(environment, name):
    filename = required(environment, name)

    try:
        path = Path(filename)

        if not path.is_file():
            raise OSError()

        with path.open("rb") as stream:
            value = stream.read(4097)

    except OSError:
        raise ConfigurationError(
            f"Unable to read secret file: {name}"
        ) from None

    if len(value) > 4096:
        raise ConfigurationError(
            f"Secret file exceeds size limit: {name}"
        )

    value = value.rstrip(b"\r\n")

    if not value:
        raise ConfigurationError(
            f"Empty secret file: {name}"
        )

    return value


def certificate_file(environment, name, optional=False):
    if optional:
        filename = environment.get(name, "")

        if filename == "":
            return ""
    else:
        filename = required(environment, name)

    try:
        path = Path(filename)

        if not path.is_file():
            raise OSError()

        with path.open("rb") as stream:
            if not stream.read(1):
                raise OSError()

    except (OSError, TypeError, ValueError):
        raise ConfigurationError(
            f"Certificate file unavailable: {name}"
        ) from None

    return filename


def read_password(environment):
    value = read_secret(
        environment,
        "LEDGER_DB_PASSWORD_FILE",
    )

    try:
        password = value.decode("utf-8")

    except UnicodeDecodeError:
        raise ConfigurationError(
            "Invalid database password encoding"
        ) from None

    if "\x00" in password:
        raise ConfigurationError(
            "Invalid database password"
        )

    return password


def read_cursor_key(environment):
    encoded = read_secret(
        environment,
        "LEDGER_CURSOR_KEY_FILE",
    )

    try:
        decoded = base64.b64decode(
            encoded,
            validate=True,
        )

    except (ValueError, binascii.Error):
        raise ConfigurationError(
            "Invalid pagination key encoding"
        ) from None

    if len(decoded) != 32:
        raise ConfigurationError(
            "Pagination key must contain exactly 32 bytes"
        )

    if base64.b64encode(decoded) != encoded:
        raise ConfigurationError(
            "Noncanonical pagination key encoding"
        )

    return decoded


@dataclass(frozen=True)
class RuntimeSettings:
    database: DatabaseSettings
    jwks_origin: str
    jwks_ca_file: str
    cursor_key: bytes = field(repr=False)

    @classmethod
    def from_environment(cls, environment=None):
        env = (
            os.environ
            if environment is None
            else environment
        )

        password = read_password(env)
        cursor_key = read_cursor_key(env)

        origin = required(
            env,
            "LEDGER_JWKS_ORIGIN",
        )

        jwks_ca = certificate_file(
            env,
            "LEDGER_JWKS_CA_FILE",
        )

        database_ca = certificate_file(
            env,
            "LEDGER_DB_CA_FILE",
        )

        client_cert = certificate_file(
            env,
            "LEDGER_DB_CLIENT_CERT_FILE",
            optional=True,
        )

        client_key = certificate_file(
            env,
            "LEDGER_DB_CLIENT_KEY_FILE",
            optional=True,
        )

        try:
            database = DatabaseSettings(
                host=required(env, "LEDGER_DB_HOST"),
                port=integer(env, "LEDGER_DB_PORT", 5432),
                database=required(
                    env, "LEDGER_DB_NAME"
                ),
                username=required(
                    env, "LEDGER_DB_USERNAME"
                ),
                password=password,
                ssl_root_cert=database_ca,
                ssl_cert=client_cert,
                ssl_key=client_key,
                pool_size=integer(
                    env, "LEDGER_DB_POOL_SIZE", 2
                ),
                pool_timeout_seconds=integer(
                    env, "LEDGER_DB_POOL_TIMEOUT", 2
                ),
                connect_timeout_seconds=integer(
                    env, "LEDGER_DB_CONNECT_TIMEOUT", 3
                ),
                statement_timeout_ms=integer(
                    env, "LEDGER_DB_STATEMENT_TIMEOUT", 3000
                ),
            )

            # Construct the existing transport to validate
            # origin and CA configuration without a request.
            JWKSFetcher(origin, ca_file=jwks_ca)

        except ConfigurationError:
            raise

        except (ValueError, OSError, TypeError):
            raise ConfigurationError(
                "Invalid database or JWKS configuration"
            ) from None

        return cls(
            database=database,
            jwks_origin=origin,
            jwks_ca_file=jwks_ca,
            cursor_key=cursor_key,
        )
