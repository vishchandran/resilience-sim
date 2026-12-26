"""Ledger runtime dependency composition."""

from contextlib import asynccontextmanager

from .account_service import AccountService
from .authentication import AuthenticationService
from .api.customer_identity import CustomerIdentity
from .api.health import DependencyHealth, build_health_router
from .configuration import RuntimeSettings
from .factory import create_app
from .infrastructure.account_repository import (
    PostgresAccountRepository,
)
from .infrastructure.database import create_database_engine
from .infrastructure.jwks import JWKSCache
from .infrastructure.transport import JWKSFetcher
from .pagination import CursorCodec


def create_runtime_app(settings=None):
    if settings is None:
        settings = RuntimeSettings.from_environment()

    engine = create_database_engine(settings.database)

    try:
        fetcher = JWKSFetcher(
            settings.jwks_origin,
            ca_file=settings.jwks_ca_file,
        )

        keys = JWKSCache(fetcher)

        repository = PostgresAccountRepository(engine)
        service = AccountService(repository)

        identity = CustomerIdentity(
            AuthenticationService(keys)
        )

        cursor_codec = CursorCodec(settings.cursor_key)

        health = DependencyHealth(engine, keys)

        @asynccontextmanager
        async def lifespan(app):
            try:
                yield
            finally:
                engine.dispose()

        app = create_app(
            service,
            identity,
            cursor_codec,
        )

        app.router.lifespan_context = lifespan

        app.include_router(
            build_health_router(health)
        )

        return app

    except BaseException:
        engine.dispose()
        raise
