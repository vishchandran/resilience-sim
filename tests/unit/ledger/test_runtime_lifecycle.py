import asyncio
import secrets

from types import SimpleNamespace
from unittest.mock import Mock, MagicMock

import pytest

from application.api.health import DependencyHealth
from application.runtime import create_runtime_app

from test_banking_http import request


@pytest.fixture
def engine():
    engine = MagicMock()

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.scalar_one.return_value = 1

    return engine


@pytest.fixture
def keys():
    keys = Mock()
    keys.ready.return_value = True

    return keys


@pytest.fixture
def health(engine, keys):
    return DependencyHealth(engine, keys)


def test_database_ready(health, engine):
    assert health.database_ready() is True

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    statements = [
        str(call.args[0])
        for call in connection.execute.call_args_list
    ]

    assert statements == [
        "SET TRANSACTION READ ONLY",
        "SELECT 1",
    ]


def test_database_unavailable(health, engine):
    engine.connect.side_effect = RuntimeError(
        "synthetic database failure"
    )

    assert health.database_ready() is False


def test_unexpected_database_result(health, engine):
    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.scalar_one.return_value = 0

    assert health.database_ready() is False


def test_verification_ready(health, keys):
    assert health.verification_ready() is True
    keys.ready.assert_called_once()


def test_verification_unavailable(health, keys):
    keys.ready.return_value = False

    assert health.verification_ready() is False


def test_verification_exception(health, keys):
    keys.ready.side_effect = RuntimeError(
        "synthetic JWKS failure"
    )

    assert health.verification_ready() is False


@pytest.fixture
def settings():
    return SimpleNamespace(
        database=Mock(),
        jwks_origin="https://ciam.test",
        jwks_ca_file="/synthetic/ca.crt",
        cursor_key=secrets.token_bytes(32),
    )


@pytest.fixture
def runtime_dependencies(monkeypatch, engine, keys):
    engine_factory = Mock(return_value=engine)
    fetcher_factory = Mock()
    cache_factory = Mock(return_value=keys)

    monkeypatch.setattr(
        "application.runtime.create_database_engine",
        engine_factory,
    )

    monkeypatch.setattr(
        "application.runtime.JWKSFetcher",
        fetcher_factory,
    )

    monkeypatch.setattr(
        "application.runtime.JWKSCache",
        cache_factory,
    )

    return SimpleNamespace(
        engine_factory=engine_factory,
        fetcher_factory=fetcher_factory,
        cache_factory=cache_factory,
    )


@pytest.fixture
def app(settings, runtime_dependencies):
    return create_runtime_app(settings)


def test_runtime_composition(
    app, settings, runtime_dependencies
):
    runtime_dependencies.engine_factory.assert_called_once_with(
        settings.database
    )

    runtime_dependencies.fetcher_factory.assert_called_once_with(
        settings.jwks_origin,
        ca_file=settings.jwks_ca_file,
    )

    runtime_dependencies.cache_factory.assert_called_once_with(
        runtime_dependencies.fetcher_factory.return_value
    )


def test_liveness_independent_of_dependencies(
    app, engine, keys
):
    engine.connect.side_effect = RuntimeError()
    keys.ready.side_effect = RuntimeError()

    status, headers, payload = request(
        app, "/health/live"
    )

    assert status == 200
    assert payload == {"status": "live"}
    assert headers["cache-control"] == "no-store"

    engine.connect.assert_not_called()
    keys.ready.assert_not_called()


def test_readiness_healthy(app):
    status, headers, payload = request(
        app, "/health/ready"
    )

    assert status == 200
    assert payload == {"status": "ready"}
    assert headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "database_available,keys_available",
    [
        (False, True),
        (True, False),
        (False, False),
    ],
)
def test_readiness_dependency_failure(
    app, engine, keys,
    database_available, keys_available
):
    if not database_available:
        engine.connect.side_effect = RuntimeError(
            "synthetic-sensitive-database-detail"
        )

    keys.ready.return_value = keys_available

    status, headers, payload = request(
        app, "/health/ready"
    )

    assert status == 503
    assert payload == {"status": "not_ready"}
    assert headers["cache-control"] == "no-store"


def test_readiness_recovers(app, engine, keys):
    keys.ready.return_value = False

    assert request(
        app, "/health/ready"
    )[0] == 503

    keys.ready.return_value = True

    assert request(
        app, "/health/ready"
    )[0] == 200


def test_health_routes_excluded_from_banking_schema(app):
    paths = app.openapi()["paths"]

    assert set(paths) == {
        "/api/v1/accounts",
        "/api/v1/accounts/{account_id}/balance",
        "/api/v1/accounts/{account_id}/transactions",
    }


def test_runtime_preserves_banking_authentication(app):
    status, headers, payload = request(
        app, "/api/v1/accounts"
    )

    assert status == 401
    assert payload["code"] == "AUTHENTICATION_REQUIRED"


def test_runtime_shutdown_disposes_pool(app, engine):
    async def exercise():
        async with app.router.lifespan_context(app):
            engine.dispose.assert_not_called()

    asyncio.run(exercise())

    engine.dispose.assert_called_once()


def test_runtime_initialization_failure_disposes_pool(
    settings, runtime_dependencies, engine
):
    runtime_dependencies.fetcher_factory.side_effect = (
        ValueError("Synthetic TLS initialization failure")
    )

    with pytest.raises(ValueError):
        create_runtime_app(settings)

    engine.dispose.assert_called_once()


def test_runtime_configuration_failure_prevents_engine(
    monkeypatch, runtime_dependencies
):
    from application.configuration import ConfigurationError

    loader = Mock(
        side_effect=ConfigurationError(
            "Synthetic configuration failure"
        )
    )

    monkeypatch.setattr(
        "application.runtime.RuntimeSettings.from_environment",
        loader,
    )

    with pytest.raises(ConfigurationError):
        create_runtime_app()

    runtime_dependencies.engine_factory.assert_not_called()


def test_uvicorn_factory_entrypoint(monkeypatch):
    from application import main

    factory = Mock()

    monkeypatch.setattr(
        main,
        "create_runtime_app",
        factory,
    )

    assert main.create_app() is factory.return_value
    factory.assert_called_once_with()
