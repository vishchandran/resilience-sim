"""Bounded PostgreSQL connectivity for read-only account APIs."""

from dataclasses import dataclass, field
from pathlib import Path


class DatabaseConfigurationError(ValueError):
    """Invalid database configuration."""


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    username: str
    password: str = field(repr=False)
    ssl_root_cert: str = ""
    ssl_cert: str = ""
    ssl_key: str = ""
    pool_size: int = 2
    pool_timeout_seconds: int = 2
    connect_timeout_seconds: int = 3
    statement_timeout_ms: int = 3000

    def __post_init__(self):
        for name in (
            "host",
            "database",
            "username",
            "password",
            "ssl_root_cert",
        ):
            value = getattr(self, name)

            if not isinstance(value, str) or not value.strip():
                raise DatabaseConfigurationError(
                    f"Missing or invalid {name}"
                )

        if (
            type(self.port) is not int
            or not 1 <= self.port <= 65535
        ):
            raise DatabaseConfigurationError(
                "Invalid database port"
            )

        if self.username.lower() in {
            "postgres",
            "root",
            "admin",
        }:
            raise DatabaseConfigurationError(
                "Privileged database identity prohibited"
            )

        if bool(self.ssl_cert) != bool(self.ssl_key):
            raise DatabaseConfigurationError(
                "Client certificate and key must be paired"
            )

        limits = {
            "pool_size": (1, 4),
            "pool_timeout_seconds": (1, 10),
            "connect_timeout_seconds": (1, 10),
            "statement_timeout_ms": (100, 10000),
        }

        for name, (minimum, maximum) in limits.items():
            value = getattr(self, name)

            if (
                type(value) is not int
                or not minimum <= value <= maximum
            ):
                raise DatabaseConfigurationError(
                    f"Invalid {name}"
                )

    def validate_tls_files(self):
        paths = [self.ssl_root_cert]

        if self.ssl_cert:
            paths.extend([self.ssl_cert, self.ssl_key])

        for value in paths:
            path = Path(value)

            if not path.is_file():
                raise DatabaseConfigurationError(
                    "Required database TLS file unavailable"
                )

    def connection_arguments(self):
        arguments = {
            "sslmode": "verify-full",
            "sslrootcert": self.ssl_root_cert,
            "connect_timeout": self.connect_timeout_seconds,
            "options": (
                "-c default_transaction_read_only=on "
                f"-c statement_timeout={self.statement_timeout_ms}"
            ),
        }

        if self.ssl_cert:
            arguments["sslcert"] = self.ssl_cert
            arguments["sslkey"] = self.ssl_key

        return arguments

    def pool_arguments(self):
        return {
            "pool_size": self.pool_size,
            "max_overflow": 0,
            "pool_timeout": self.pool_timeout_seconds,
            "pool_pre_ping": True,
            "pool_reset_on_return": "rollback",
            "isolation_level": "REPEATABLE READ",
            "echo": False,
            "hide_parameters": True,
        }


def create_database_engine(settings: DatabaseSettings):
    """Create a bounded engine without opening a connection."""

    settings.validate_tls_files()

    from sqlalchemy import URL, create_engine

    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.username,
        password=settings.password,
        host=settings.host,
        port=settings.port,
        database=settings.database,
    )

    return create_engine(
        url,
        connect_args=settings.connection_arguments(),
        **settings.pool_arguments(),
    )
