import asyncio
import json

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import urlsplit
from uuid import UUID

import pytest

from fastapi import FastAPI
from jsonschema import Draft202012Validator, FormatChecker

from application.api.banking_errors import ERRORS, problem
from application.api.banking_routes import build_banking_router

from application.domain.identity import (
    IdentityDomain,
    AuthenticationRejected,
    AuthorizationRejected,
    VerificationUnavailable,
)

from application.infrastructure.ledger_transport import (
    LedgerResponse,
    UpstreamUnavailable,
    UpstreamTimeout,
)

BASE = "/api/v1/accounts"
ACCOUNT = UUID(int=101)
TOKEN = "header.payload.signature"
AUTH = ("authorization", "Bearer " + TOKEN)
CORRELATION = ("x-correlation-id", "request-001")

CONTRACT = json.loads(
    Path("contracts/banking/v1/openapi.json").read_text()
)


def validate_problem(payload):
    Draft202012Validator(
        {
            "$ref": "#/components/schemas/Problem",
            "components": CONTRACT["components"],
        },
        format_checker=FormatChecker(),
    ).validate(payload)


def request(app, target, headers=(), method="GET"):
    async def execute():
        url = urlsplit(target)
        messages = []
        received = False

        async def receive():
            nonlocal received

            if not received:
                received = True

                return {
                    "type": "http.request",
                    "body": b"",
                    "more_body": False,
                }

            await asyncio.Event().wait()

        async def send(message):
            messages.append(message)

        await asyncio.wait_for(
            app(
                {
                    "type": "http",
                    "asgi": {
                        "version": "3.0",
                        "spec_version": "2.4",
                    },
                    "http_version": "1.1",
                    "method": method,
                    "scheme": "https",
                    "path": url.path,
                    "raw_path": url.path.encode(),
                    "query_string": url.query.encode(),
                    "root_path": "",
                    "headers": [
                        (b"host", b"gateway.test"),
                        *[
                            (name.encode(), value.encode())
                            for name, value in headers
                        ],
                    ],
                    "client": ("127.0.0.1", 12345),
                    "server": ("gateway.test", 443),
                },
                receive,
                send,
            ),
            timeout=5,
        )

        start = next(
            message for message in messages
            if message["type"] == "http.response.start"
        )

        body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )

        return (
            start["status"],
            {
                name.decode(): value.decode()
                for name, value in start["headers"]
            },
            json.loads(body),
        )

    return asyncio.run(execute())


@pytest.fixture
def authentication():
    service = Mock()

    service.authenticate.return_value = SimpleNamespace(
        domain=IdentityDomain.CUSTOMER,
    )

    return service


@pytest.fixture
def transport():
    service = Mock()

    service.get.return_value = LedgerResponse(
        200,
        {"accounts": []},
    )

    return service


@pytest.fixture
def app(authentication, transport):
    app = FastAPI()

    app.include_router(
        build_banking_router(authentication, transport)
    )

    return app


def assert_problem(response, status, code):
    actual, headers, payload = response

    assert actual == status
    assert payload["code"] == code
    assert payload["status"] == status

    validate_problem(payload)

    assert headers["cache-control"] == "no-store"
    assert headers["x-correlation-id"] == (
        payload["correlation_id"]
    )

    assert headers["content-type"].startswith(
        "application/problem+json"
    )

    return payload


@pytest.mark.parametrize("code", list(ERRORS))
def test_error_contract(code):
    response = problem(code, "request-001")

    payload = json.loads(response.body)

    validate_problem(payload)

    assert payload["code"] == code
    assert payload["status"] == ERRORS[code][0]
    assert payload["retryable"] == ERRORS[code][1]


def test_accounts_forwarding(app, authentication, transport):
    status, headers, payload = request(
        app,
        BASE,
        [AUTH, CORRELATION],
    )

    assert status == 200
    assert payload == {"accounts": []}

    authentication.authenticate.assert_called_once_with(TOKEN, IdentityDomain.CUSTOMER, required_roles=('customer',))

    transport.get.assert_called_once_with(
        "accounts",
        AUTH[1],
        CORRELATION[1],
        account_id=None,
        query=(),
    )

    assert headers["cache-control"] == "no-store"
    assert headers["x-correlation-id"] == CORRELATION[1]


@pytest.mark.parametrize(
    "operation,query",
    [
        ("balance", ""),
        ("transactions", "?limit=25&cursor=abc.def"),
    ],
)
def test_account_detail_forwarding(
    app, transport, operation, query
):
    if operation == "balance":
        transport.get.return_value = LedgerResponse(
            200,
            {
                "account_id": str(ACCOUNT),
                "currency": "CAD",
                "posted_balance": "1250.7500",
                "reserved_balance": "250.1250",
                "available_balance": "1000.6250",
                "as_of": "2026-12-25T00:00:00Z",
            },
        )
    else:
        transport.get.return_value = LedgerResponse(
            200,
            {"postings": [], "next_cursor": None},
        )

    status, _, _ = request(
        app,
        f"{BASE}/{ACCOUNT}/{operation}{query}",
        [AUTH, CORRELATION],
    )

    assert status == 200

    expected_query = (
        (("limit", "25"), ("cursor", "abc.def"))
        if query else ()
    )

    transport.get.assert_called_once_with(
        operation,
        AUTH[1],
        CORRELATION[1],
        account_id=ACCOUNT,
        query=expected_query,
    )


def test_missing_credentials(app, authentication, transport):
    assert_problem(
        request(app, BASE),
        401,
        "AUTHENTICATION_REQUIRED",
    )

    authentication.authenticate.assert_not_called()
    transport.get.assert_not_called()


@pytest.mark.parametrize(
    "headers",
    [
        [("authorization", "Basic invalid")],
        [("authorization", "Bearer invalid")],
        [AUTH, AUTH],
    ],
)
def test_invalid_credentials(
    app, authentication, transport, headers
):
    assert_problem(
        request(app, BASE, headers),
        401,
        "AUTHENTICATION_REJECTED",
    )

    authentication.authenticate.assert_not_called()
    transport.get.assert_not_called()


@pytest.mark.parametrize(
    "exception,status,code",
    [
        (AuthenticationRejected, 401, "AUTHENTICATION_REJECTED"),
        (AuthorizationRejected, 403, "ACCESS_DENIED"),
        (VerificationUnavailable, 503, "SERVICE_UNAVAILABLE"),
    ],
)
def test_authentication_failure(
    app, authentication, transport,
    exception, status, code,
):
    authentication.authenticate.side_effect = exception

    assert_problem(
        request(app, BASE, [AUTH]),
        status,
        code,
    )

    transport.get.assert_not_called()


def test_workforce_principal_rejected(
    app, authentication, transport
):
    authentication.authenticate.return_value.domain = (
        IdentityDomain.WORKFORCE
    )

    assert_problem(
        request(app, BASE, [AUTH]),
        403,
        "ACCESS_DENIED",
    )

    transport.get.assert_not_called()


def test_identity_header_spoofing(app, transport):
    status, _, _ = request(
        app,
        BASE,
        [
            AUTH,
            CORRELATION,
            ("x-customer-id", "spoofed"),
            ("x-user-id", "spoofed"),
            ("cookie", "synthetic-cookie"),
        ],
    )

    assert status == 200

    transport.get.assert_called_once_with(
        "accounts",
        AUTH[1],
        CORRELATION[1],
        account_id=None,
        query=(),
    )


@pytest.mark.parametrize(
    "target",
    [
        BASE + "?customer_id=other",
        BASE + "/invalid/balance",
        f"{BASE}/{ACCOUNT}/balance?limit=1",
        f"{BASE}/{ACCOUNT}/transactions?limit=0",
        f"{BASE}/{ACCOUNT}/transactions?limit=101",
        f"{BASE}/{ACCOUNT}/transactions?limit=1&limit=2",
        f"{BASE}/{ACCOUNT}/transactions?cursor=",
        f"{BASE}/{ACCOUNT}/transactions?unexpected=1",
    ],
)
def test_invalid_parameters(app, transport, target):
    assert_problem(
        request(app, target, [AUTH]),
        422,
        "VALIDATION_FAILED",
    )

    transport.get.assert_not_called()


@pytest.mark.parametrize(
    "exception,status,code",
    [
        (UpstreamUnavailable, 503, "SERVICE_UNAVAILABLE"),
        (UpstreamTimeout, 504, "UPSTREAM_TIMEOUT"),
        (RuntimeError, 500, "INTERNAL_ERROR"),
    ],
)
def test_upstream_failure(
    app, transport, exception, status, code
):
    transport.get.side_effect = exception(
        "synthetic-sensitive-detail"
    )

    payload = assert_problem(
        request(app, BASE, [AUTH]),
        status,
        code,
    )

    assert "synthetic-sensitive-detail" not in str(payload)

    transport.get.assert_called_once()


def test_unconfigured_transport(authentication):
    app = FastAPI()

    app.include_router(
        build_banking_router(authentication, None)
    )

    assert_problem(
        request(app, BASE, [AUTH]),
        503,
        "SERVICE_UNAVAILABLE",
    )


@pytest.mark.parametrize(
    "code",
    [
        "AUTHENTICATION_REJECTED",
        "ACCESS_DENIED",
        "RESOURCE_NOT_FOUND",
        "VALIDATION_FAILED",
        "RATE_LIMIT_EXCEEDED",
        "INTERNAL_ERROR",
        "SERVICE_UNAVAILABLE",
        "UPSTREAM_TIMEOUT",
    ],
)
def test_upstream_error_sanitization(
    app, transport, code
):
    status = ERRORS[code][0]

    transport.get.return_value = LedgerResponse(
        status,
        {
            "status": status,
            "code": code,
            "correlation_id": CORRELATION[1],
            "detail": "synthetic-sensitive-detail",
        },
        retry_after="7",
    )

    payload = assert_problem(
        request(
            app,
            f"{BASE}/{ACCOUNT}/balance",
            [AUTH, CORRELATION],
        ),
        status,
        code,
    )

    assert "synthetic-sensitive-detail" not in str(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {"status": 503, "code": "UNKNOWN"},
        {"status": 500, "code": "SERVICE_UNAVAILABLE"},
        {
            "status": 503,
            "code": "SERVICE_UNAVAILABLE",
            "correlation_id": "unrelated-request",
        },
    ],
)
def test_invalid_upstream_error(app, transport, payload):
    transport.get.return_value = LedgerResponse(
        503, payload
    )

    assert_problem(
        request(app, BASE, [AUTH, CORRELATION]),
        503,
        "SERVICE_UNAVAILABLE",
    )


def test_invalid_correlation_replaced(app, transport):
    status, headers, _ = request(
        app,
        BASE,
        [AUTH, ("x-correlation-id", "invalid value")],
    )

    assert status == 200

    generated = headers["x-correlation-id"]

    assert str(UUID(generated)) == generated
    assert transport.get.call_args.args[2] == generated


@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "PATCH", "DELETE"],
)
def test_write_operations_not_forwarded(
    app, transport, method
):
    status, _, _ = request(
        app, BASE, [AUTH], method=method
    )

    assert status == 405
    transport.get.assert_not_called()
