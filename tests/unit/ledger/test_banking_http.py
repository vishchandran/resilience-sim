import asyncio
import json
import secrets

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import urlsplit
from uuid import UUID

import pytest

from jsonschema import Draft202012Validator, FormatChecker
from sqlalchemy.exc import OperationalError

from application.account_service import AccountService
from application.authentication import AuthenticationService
from application.api.customer_identity import CustomerIdentity
from application.domain.accounts import (
    Account,
    AccountStatus,
    Balance,
    Posting,
    PostingDirection,
)
from application.factory import create_app
from application.infrastructure.jwks import JWKSCache
from application.pagination import CursorCodec

from test_cryptographic_authentication import (
    keys,
    provider,
    clock,
    claims,
    signed_token,
)

CUSTOMER_A = UUID(int=1)
CUSTOMER_B = UUID(int=99)

ACCOUNT_A = UUID(int=101)
ACCOUNT_B = UUID(int=102)
MISSING = UUID(int=999)

NOW = datetime(
    2026, 12, 25, 12, 0,
    tzinfo=timezone.utc,
)

BASE = "/api/v1/accounts"

CONTRACT = json.loads(
    Path("contracts/banking/v1/openapi.json").read_text()
)


def validate_schema(payload, name):
    validator = Draft202012Validator(
        {
            "$ref": f"#/components/schemas/{name}",
            "components": CONTRACT["components"],
        },
        format_checker=FormatChecker(),
    )

    validator.validate(payload)


async def request_async(app, target, headers, method):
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

    raw_headers = [(b"host", b"ledger.test")]

    raw_headers.extend(
        (name.lower().encode(), value.encode())
        for name, value in headers
    )

    scope = {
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
        "headers": raw_headers,
        "client": ("127.0.0.1", 12345),
        "server": ("ledger.test", 443),
    }

    await asyncio.wait_for(
        app(scope, receive, send),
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

    response_headers = {
        name.decode().lower(): value.decode()
        for name, value in start["headers"]
    }

    return (
        start["status"],
        response_headers,
        json.loads(body) if body else None,
    )


def request(app, target, headers=(), method="GET"):
    return asyncio.run(
        request_async(app, target, headers, method)
    )


def auth(token):
    return [("Authorization", "Bearer " + token)]


def assert_problem(response, status, code):
    actual, headers, payload = response

    assert actual == status
    assert payload["status"] == status
    assert payload["code"] == code

    validate_schema(payload, "Problem")

    assert headers["cache-control"] == "no-store"

    assert headers["x-correlation-id"] == (
        payload["correlation_id"]
    )

    assert headers["content-type"].startswith(
        "application/problem+json"
    )

    if status == 401:
        assert headers["www-authenticate"] == "Bearer"

    if status == 503:
        assert headers["retry-after"] == "5"

    return payload


@pytest.fixture
def token(keys):
    return signed_token(keys)


@pytest.fixture
def other_token(keys):
    payload = claims()
    payload["sub"] = str(CUSTOMER_B)

    return signed_token(keys, payload)


@pytest.fixture
def repository():
    repo = Mock()

    ownership = {
        CUSTOMER_A: ACCOUNT_A,
        CUSTOMER_B: ACCOUNT_B,
    }

    def list_accounts(customer_id):
        account_id = ownership.get(customer_id)

        if account_id is None:
            return ()

        return (
            Account(
                account_id,
                "CAD",
                AccountStatus.ACTIVE,
            ),
        )

    def get_balance(customer_id, account_id):
        if ownership.get(customer_id) != account_id:
            return None

        return Balance(
            account_id,
            "CAD",
            Decimal("1250.7500"),
            Decimal("250.1250"),
            NOW,
        )

    postings = tuple(
        Posting(
            UUID(int=number),
            1,
            UUID(int=number + 100),
            PostingDirection.CREDIT,
            Decimal("10.0000"),
            "CAD",
            NOW,
        )
        for number in (503, 502, 501)
    )

    def get_postings(
        customer_id, account_id, limit, boundary
    ):
        if ownership.get(customer_id) != account_id:
            return None

        if customer_id == CUSTOMER_B:
            return ()

        selected = postings

        if boundary is not None:
            selected = tuple(
                posting
                for posting in selected
                if (
                    posting.posted_at,
                    posting.journal_id,
                    posting.line_number,
                ) < (
                    boundary.posted_at,
                    boundary.journal_id,
                    boundary.line_number,
                )
            )

        return selected[:limit]

    repo.list_accounts.side_effect = list_accounts
    repo.get_balance.side_effect = get_balance
    repo.get_postings.side_effect = get_postings

    return repo


@pytest.fixture
def app(repository, provider, clock):
    cache = JWKSCache(
        provider,
        clock=clock,
        refresh_seconds=60,
        max_age_seconds=300,
        retry_seconds=5,
    )

    return create_app(
        AccountService(repository),
        CustomerIdentity(AuthenticationService(cache)),
        CursorCodec(secrets.token_bytes(32)),
    )


def test_account_list(app, token):
    status, headers, body = request(
        app, BASE, auth(token)
    )

    assert status == 200
    validate_schema(body, "AccountList")

    assert len(body["accounts"]) == 1
    assert body["accounts"][0]["account_id"] == str(
        ACCOUNT_A
    )

    assert headers["cache-control"] == "no-store"
    assert headers["x-correlation-id"]


def test_balance_exact_money(app, token):
    status, headers, body = request(
        app,
        f"{BASE}/{ACCOUNT_A}/balance",
        auth(token),
    )

    assert status == 200
    validate_schema(body, "Balance")

    assert body["posted_balance"] == "1250.7500"
    assert body["reserved_balance"] == "250.1250"
    assert body["available_balance"] == "1000.6250"


def test_history_contract(app, token):
    status, _, body = request(
        app,
        f"{BASE}/{ACCOUNT_A}/transactions",
        auth(token),
    )

    assert status == 200
    validate_schema(body, "PostingHistory")
    assert len(body["postings"]) == 3
    assert body["next_cursor"] is None


def test_same_timestamp_pagination(app, token):
    route = f"{BASE}/{ACCOUNT_A}/transactions"

    status, _, first = request(
        app, route + "?limit=2", auth(token)
    )

    assert status == 200
    validate_schema(first, "PostingHistory")
    assert len(first["postings"]) == 2
    assert first["next_cursor"]

    status, _, second = request(
        app,
        route + "?limit=2&cursor=" + first["next_cursor"],
        auth(token),
    )

    assert status == 200
    validate_schema(second, "PostingHistory")
    assert len(second["postings"]) == 1
    assert second["next_cursor"] is None

    records = first["postings"] + second["postings"]

    assert len({
        posting["posting_id"]
        for posting in records
    }) == 3

    assert [
        posting["journal_id"]
        for posting in records
    ] == [
        str(UUID(int=503)),
        str(UUID(int=502)),
        str(UUID(int=501)),
    ]


def test_second_customer_isolated(app, other_token):
    status, _, body = request(
        app, BASE, auth(other_token)
    )

    assert status == 200

    assert [
        item["account_id"]
        for item in body["accounts"]
    ] == [str(ACCOUNT_B)]


def test_spoofed_identity_headers(app, token, repository):
    headers = auth(token) + [
        ("X-Customer-ID", str(CUSTOMER_B)),
        ("X-User-ID", str(CUSTOMER_B)),
        ("X-Authenticated-User", str(CUSTOMER_B)),
    ]

    status, _, body = request(app, BASE, headers)

    assert status == 200
    assert body["accounts"][0]["account_id"] == str(
        ACCOUNT_A
    )

    repository.list_accounts.assert_called_once_with(
        CUSTOMER_A
    )


@pytest.mark.parametrize(
    "target",
    [
        BASE,
        f"{BASE}/{ACCOUNT_A}/balance",
        f"{BASE}/{ACCOUNT_A}/transactions",
    ],
)
def test_missing_token(app, repository, target):
    assert_problem(
        request(app, target),
        401,
        "AUTHENTICATION_REQUIRED",
    )

    assert not repository.mock_calls


@pytest.mark.parametrize(
    "headers",
    [
        [("Authorization", "Basic invalid")],
        [("Authorization", "Bearer invalid")],
        [("Authorization", "Bearer ")],
        [
            ("Authorization", "Bearer first"),
            ("Authorization", "Bearer second"),
        ],
    ],
)
def test_invalid_authorization(app, repository, headers):
    assert_problem(
        request(app, BASE, headers),
        401,
        "AUTHENTICATION_REJECTED",
    )

    assert not repository.mock_calls


def test_invalid_signature(app, keys, repository):
    forged = signed_token(
        keys,
        key_name="untrusted",
        kid="key-a",
    )

    assert_problem(
        request(app, BASE, auth(forged)),
        401,
        "AUTHENTICATION_REJECTED",
    )

    assert not repository.mock_calls


@pytest.mark.parametrize(
    "suffix",
    ["balance", "transactions"],
)
def test_cross_customer_indistinguishable(
    app, token, suffix
):
    headers = auth(token) + [
        ("X-Correlation-ID", "isolation-check")
    ]

    cross = assert_problem(
        request(
            app,
            f"{BASE}/{ACCOUNT_B}/{suffix}",
            headers,
        ),
        404,
        "RESOURCE_NOT_FOUND",
    )

    missing = assert_problem(
        request(
            app,
            f"{BASE}/{MISSING}/{suffix}",
            headers,
        ),
        404,
        "RESOURCE_NOT_FOUND",
    )

    assert cross == missing


@pytest.mark.parametrize(
    "target",
    [
        f"{BASE}/invalid/balance",
        f"{BASE}/invalid/transactions",
        BASE + "?customer_id=123",
        f"{BASE}/{ACCOUNT_A}/balance?extra=1",
        f"{BASE}/{ACCOUNT_A}/transactions?limit=0",
        f"{BASE}/{ACCOUNT_A}/transactions?limit=101",
        f"{BASE}/{ACCOUNT_A}/transactions?limit=-1",
        f"{BASE}/{ACCOUNT_A}/transactions?limit=abc",
        f"{BASE}/{ACCOUNT_A}/transactions?limit=1&limit=2",
        f"{BASE}/{ACCOUNT_A}/transactions?cursor=invalid",
        f"{BASE}/{ACCOUNT_A}/transactions?unexpected=1",
    ],
)
def test_invalid_parameters(
    app, token, repository, target
):
    assert_problem(
        request(app, target, auth(token)),
        422,
        "VALIDATION_FAILED",
    )

    assert not repository.mock_calls


def test_cross_customer_cursor(
    app, token, other_token
):
    status, _, first = request(
        app,
        f"{BASE}/{ACCOUNT_A}/transactions?limit=1",
        auth(token),
    )

    assert status == 200

    assert_problem(
        request(
            app,
            f"{BASE}/{ACCOUNT_B}/transactions"
            "?cursor=" + first["next_cursor"],
            auth(other_token),
        ),
        422,
        "VALIDATION_FAILED",
    )


def test_jwks_unavailable(
    app, token, provider, repository
):
    provider.available = False

    assert_problem(
        request(app, BASE, auth(token)),
        503,
        "SERVICE_UNAVAILABLE",
    )

    assert not repository.mock_calls


def test_database_unavailable(app, token, repository):
    repository.list_accounts.side_effect = (
        OperationalError(
            None, None,
            RuntimeError("synthetic-sensitive-detail"),
        )
    )

    payload = assert_problem(
        request(app, BASE, auth(token)),
        503,
        "SERVICE_UNAVAILABLE",
    )

    assert "synthetic-sensitive-detail" not in str(payload)


def test_internal_failure_sanitized(
    app, token, repository
):
    repository.list_accounts.side_effect = RuntimeError(
        "synthetic-internal-detail"
    )

    payload = assert_problem(
        request(app, BASE, auth(token)),
        500,
        "INTERNAL_ERROR",
    )

    assert "synthetic-internal-detail" not in str(payload)


def test_valid_correlation_preserved(app, token):
    status, headers, _ = request(
        app,
        BASE,
        auth(token) + [
            ("X-Correlation-ID", "request-001")
        ],
    )

    assert status == 200
    assert headers["x-correlation-id"] == "request-001"


@pytest.mark.parametrize(
    "values",
    [
        ["invalid correlation"],
        ["x" * 129],
        ["duplicate-a", "duplicate-b"],
    ],
)
def test_invalid_correlation_replaced(app, token, values):
    status, headers, _ = request(
        app,
        BASE,
        auth(token) + [
            ("X-Correlation-ID", value)
            for value in values
        ],
    )

    assert status == 200

    generated = headers["x-correlation-id"]

    assert generated not in values
    assert str(UUID(generated)) == generated


@pytest.mark.parametrize(
    "target",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_framework_documentation_not_exposed(app, target):
    status, headers, _ = request(app, target)

    assert status == 404
    assert headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "PATCH", "DELETE"],
)
def test_write_methods_not_exposed(
    app, token, repository, method
):
    status, headers, _ = request(
        app, BASE, auth(token), method=method
    )

    assert status == 405
    assert headers["cache-control"] == "no-store"
    assert not repository.mock_calls


@pytest.mark.parametrize(
    "roles, expected, code",
    [
        (["customer"], 200, None),
        (["customer", "operator"], 200, None),
        ([], 403, "ACCESS_DENIED"),
        (["operator"], 403, "ACCESS_DENIED"),
        (["Customer"], 403, "ACCESS_DENIED"),
        (["customer-admin"], 403, "ACCESS_DENIED"),
        ("customer", 401, "AUTHENTICATION_REJECTED"),
        ([123], 401, "AUTHENTICATION_REJECTED"),
    ],
)
def test_signed_customer_role_enforcement(
    app, keys, repository, roles, expected, code
):
    payload = claims()
    payload["roles"] = roles
    value = signed_token(keys, payload)
    response = request(app, BASE, auth(value))

    if expected == 200:
        assert response[0] == 200
        assert repository.mock_calls
    else:
        assert_problem(response, expected, code)
        assert not repository.mock_calls
