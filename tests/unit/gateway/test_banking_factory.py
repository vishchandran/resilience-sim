import inspect

from unittest.mock import Mock

import pytest

from application.factory import create_app

from application.ledger_configuration import (
    VARIABLES,
    LedgerConfigurationError,
    configure_ledger_transport,
)

from test_banking_forwarding import (
    request,
    assert_problem,
    BASE,
    AUTH,
)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def configuration():
    return {
        "GATEWAY_LEDGER_ORIGIN":
            "https://ledger.test:8443",
        "GATEWAY_LEDGER_CA_FILE":
            "/synthetic/ca.pem",
        "GATEWAY_LEDGER_CLIENT_CERT_FILE":
            "/synthetic/client.pem",
        "GATEWAY_LEDGER_CLIENT_KEY_FILE":
            "/synthetic/client.key",
    }


@pytest.fixture
def fetch():
    return Mock(
        side_effect=RuntimeError(
            "Synthetic JWKS dependency unavailable"
        )
    )


def test_configuration_absent():
    assert configure_ledger_transport({}) is None


@pytest.mark.parametrize("name", VARIABLES)
def test_partial_configuration(configuration, name):
    configuration.pop(name)

    with pytest.raises(LedgerConfigurationError):
        configure_ledger_transport(configuration)


@pytest.mark.parametrize("name", VARIABLES)
@pytest.mark.parametrize("value", ["", " ", " invalid "])
def test_invalid_configuration_value(
    configuration, name, value
):
    configuration[name] = value

    with pytest.raises(LedgerConfigurationError):
        configure_ledger_transport(configuration)


def test_complete_configuration(
    monkeypatch, configuration
):
    constructor = Mock()

    monkeypatch.setattr(
        "application.ledger_configuration.LedgerTransport",
        constructor,
    )

    result = configure_ledger_transport(configuration)

    assert result is constructor.return_value

    constructor.assert_called_once_with(
        *(configuration[name] for name in VARIABLES)
    )


@pytest.mark.parametrize(
    "exception",
    [ValueError, OSError, TypeError],
)
def test_configuration_error_sanitization(
    monkeypatch, configuration, exception
):
    constructor = Mock(
        side_effect=exception(
            "synthetic-sensitive-detail"
        )
    )

    monkeypatch.setattr(
        "application.ledger_configuration.LedgerTransport",
        constructor,
    )

    with pytest.raises(LedgerConfigurationError) as error:
        configure_ledger_transport(configuration)

    assert "synthetic-sensitive-detail" not in str(
        error.value
    )


def test_backward_compatible_factory_signature():
    parameters = inspect.signature(create_app).parameters

    assert parameters["fetch"].default is None
    assert "ledger_transport" in parameters


def test_existing_routes_preserved(fetch):
    app = create_app(fetch=fetch)

    paths = app.openapi()["paths"]

    assert "/validation/customer" in paths
    assert "/validation/workforce" in paths


def test_banking_routes_registered(fetch):
    app = create_app(fetch=fetch)

    paths = app.openapi()["paths"]

    expected = {
        BASE,
        BASE + "/{account_id}/balance",
        BASE + "/{account_id}/transactions",
    }

    actual = {
        path for path in paths
        if path.startswith(BASE)
    }

    assert actual == expected

    for path in expected:
        assert set(paths[path]) == {"get"}


def test_existing_liveness_preserved(fetch):
    app = create_app(fetch=fetch)

    status, _, _ = request(app, "/health/live")

    assert status == 200


def test_banking_requires_authentication(fetch):
    transport = Mock()

    app = create_app(
        fetch=fetch,
        ledger_transport=transport,
    )

    assert_problem(
        request(app, BASE),
        401,
        "AUTHENTICATION_REQUIRED",
    )

    transport.get.assert_not_called()


def test_invalid_token_never_forwarded(fetch):
    transport = Mock()

    app = create_app(
        fetch=fetch,
        ledger_transport=transport,
    )

    assert_problem(
        request(app, BASE, [AUTH]),
        401,
        "AUTHENTICATION_REJECTED",
    )

    transport.get.assert_not_called()


def test_factory_loads_environment_transport(
    monkeypatch, fetch
):
    loader = Mock(return_value=Mock())

    monkeypatch.setattr(
        "application.factory.configure_ledger_transport",
        loader,
    )

    create_app(fetch=fetch)

    loader.assert_called_once_with()


def test_explicit_transport_bypasses_environment(
    monkeypatch, fetch
):
    loader = Mock()

    monkeypatch.setattr(
        "application.factory.configure_ledger_transport",
        loader,
    )

    create_app(
        fetch=fetch,
        ledger_transport=Mock(),
    )

    loader.assert_not_called()


def test_explicit_disabled_transport(
    monkeypatch, fetch
):
    loader = Mock()

    monkeypatch.setattr(
        "application.factory.configure_ledger_transport",
        loader,
    )

    create_app(
        fetch=fetch,
        ledger_transport=None,
    )

    loader.assert_not_called()


def test_partial_configuration_prevents_initialization(
    monkeypatch, fetch
):
    monkeypatch.setenv(
        "GATEWAY_LEDGER_ORIGIN",
        "https://ledger.test",
    )

    with pytest.raises(LedgerConfigurationError):
        create_app(fetch=fetch)
