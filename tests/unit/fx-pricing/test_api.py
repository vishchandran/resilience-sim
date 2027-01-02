from datetime import datetime, timedelta, timezone
from decimal import Decimal
import secrets
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient

from application.factory import create_app
from application.api import routes
from application.tls_protocol import (
    PEER_CERTIFICATE_SCOPE_KEY,
)

from application.domain.quotation import (
    Pricing,
    PricingUnavailable,
    QuoteExpired,
    Rate,
    create_quote,
)

from application.infrastructure.quote_repository import (
    QuoteConflict,
)

from application.infrastructure.confirmation_repository import (
    Confirmation,
)


NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def credentials():
    return {
        "GMT": secrets.token_hex(32).encode(),
        "WIRE": secrets.token_hex(32).encode(),
    }


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def client_factory(credentials, connection):
    app = create_app(
        credentials,
        lambda: connection,
    )

    def client(identity=None):
        async def certificate_app(scope, receive, send):
            if scope["type"] == "http" and identity:
                scope = dict(scope)
                scope[PEER_CERTIFICATE_SCOPE_KEY] = {
                    "subjectAltName": (
                        ("DNS", identity),
                    ),
                }

            await app(scope, receive, send)

        return TestClient(certificate_app)

    return client


@pytest.fixture
def headers(credentials):
    return {
        "Authorization": (
            "Bearer " + credentials["GMT"].decode()
        ),
    }


@pytest.fixture
def payload():
    return {
        "operation_id": str(uuid4()),
        "payment": {
            "customer_id": str(uuid4()),
            "source_account_id": str(uuid4()),
            "product": "GMT",
            "source_currency": "CAD",
            "target_currency": "USD",
            "source_amount": "100.0000",
            "beneficiary_name": "Synthetic Beneficiary",
            "beneficiary_account": "SYNTHETIC-001",
            "beneficiary_country": "US",
            "payment_purpose": "Synthetic payment",
        },
    }


@pytest.fixture
def gmt(client_factory):
    return client_factory(
        "gmt-01.ca.dev.resilience.internal"
    )


def quote_for(details):
    return create_quote(
        uuid4(),
        details,
        Rate(
            uuid4(),
            "CAD",
            "USD",
            Decimal("0.75000000"),
            NOW - timedelta(minutes=1),
            NOW + timedelta(minutes=5),
        ),
        Pricing(
            "synthetic-pricing-v1",
            details.product,
            "CAD",
            "USD",
            Decimal("2.0000"),
            2,
        ),
        NOW,
    )


def test_create_quote(
    gmt, headers, payload, monkeypatch, connection
):
    def persist(conn, operation_id, details, **kwargs):
        return quote_for(details)

    monkeypatch.setattr(routes, "persist_quote", persist)

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["target_amount"] == "75.0000"
    assert response.json()["total_debit_amount"] == "102.0000"
    assert response.headers["cache-control"] == "no-store"

    connection.close.assert_called_once()


def test_wire_create_quote(
    client_factory, credentials, payload, monkeypatch
):
    payload["payment"].update({
        "product": "WIRE",
        "bank_identifier": "TESTUS33",
        "beneficiary_address": "Synthetic address",
    })

    def persist(conn, operation_id, details, **kwargs):
        assert details.product == "WIRE"
        return quote_for(details)

    monkeypatch.setattr(routes, "persist_quote", persist)

    response = client_factory(
        "wire-01.ca.dev.resilience.internal"
    ).post(
        "/internal/fx/quotes",
        json=payload,
        headers={
            "Authorization": (
                "Bearer " + credentials["WIRE"].decode()
            ),
        },
    )

    assert response.status_code == 200
    assert response.json()["target_amount"] == "75.0000"


def test_missing_credentials(gmt, payload):
    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
    )

    assert response.status_code == 401


def test_missing_peer_certificate(
    client_factory, headers, payload
):
    response = client_factory().post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401


def test_wrong_certificate_product(
    client_factory, headers, payload
):
    response = client_factory(
        "wire-01.ca.dev.resilience.internal"
    ).post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 403


def test_unknown_certificate(
    client_factory, headers, payload
):
    response = client_factory(
        "unknown.ca.dev.resilience.internal"
    ).post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 403


def test_product_impersonation(gmt, headers, payload):
    payload["payment"]["product"] = "WIRE"

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "amount",
    [100.0, "100", "0.0000", "100.00001", "NaN"],
)
def test_invalid_amount(
    gmt, headers, payload, amount
):
    payload["payment"]["source_amount"] = amount

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "VALIDATION_FAILED"
    }


def test_reject_unknown_field(gmt, headers, payload):
    payload["payment"]["bypass"] = True

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 422


def test_quote_conflict(
    gmt, headers, payload, monkeypatch
):
    def fail(*args, **kwargs):
        raise QuoteConflict("Internal detail")

    monkeypatch.setattr(routes, "persist_quote", fail)

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "QUOTE_CONFLICT"


def test_pricing_unavailable(
    gmt, headers, payload, monkeypatch
):
    def fail(*args, **kwargs):
        raise PricingUnavailable("Internal detail")

    monkeypatch.setattr(routes, "persist_quote", fail)

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "PRICING_UNAVAILABLE"


def confirmation_payload(payload):
    return {
        **payload,
        "quote_id": str(uuid4()),
        "transaction_id": str(uuid4()),
        "confirmed": True,
    }


def test_confirm_quote(
    gmt, headers, payload, monkeypatch
):
    body = confirmation_payload(payload)

    def confirm(conn, request):
        return Confirmation(
            uuid4(),
            request.operation_id,
            request.quote_id,
            request.transaction_id,
            NOW,
        )

    monkeypatch.setattr(routes, "confirm_quote", confirm)

    response = gmt.post(
        "/internal/fx/confirm",
        json=body,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["quote_id"] == body["quote_id"]


def test_expired_quote(
    gmt, headers, payload, monkeypatch
):
    def fail(*args, **kwargs):
        raise QuoteExpired("Expired")

    monkeypatch.setattr(routes, "confirm_quote", fail)

    response = gmt.post(
        "/internal/fx/confirm",
        json=confirmation_payload(payload),
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "QUOTE_EXPIRED"


@pytest.mark.parametrize(
    "confirmed", [False, "true", 1, None]
)
def test_explicit_confirmation(
    gmt, headers, payload, confirmed
):
    body = confirmation_payload(payload)
    body["confirmed"] = confirmed

    response = gmt.post(
        "/internal/fx/confirm",
        json=body,
        headers=headers,
    )

    assert response.status_code == 422


def test_internal_error_sanitized(
    gmt, headers, payload, monkeypatch
):
    def fail(*args, **kwargs):
        raise RuntimeError("Sensitive internal diagnostic")

    monkeypatch.setattr(routes, "persist_quote", fail)

    response = gmt.post(
        "/internal/fx/quotes",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "SERVICE_UNAVAILABLE"
    }

    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "path", ["/docs", "/redoc", "/openapi.json"]
)
def test_public_documentation_disabled(gmt, path):
    assert gmt.get(path).status_code == 404
