"""Cryptographic regression through the integrated gateway factory."""

import base64
import hashlib
import time

from unittest.mock import Mock
from uuid import UUID, uuid4

import jwt
import pytest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from application.factory import create_app

from application.infrastructure.ledger_transport import (
    LedgerResponse,
)

from application.ledger_configuration import VARIABLES

from test_banking_forwarding import (
    request,
    assert_problem,
    BASE,
    CORRELATION,
)


CUSTOMER = UUID(int=1)
ACCOUNT = UUID(int=101)


def encode_integer(value):
    raw = value.to_bytes(
        (value.bit_length() + 7) // 8,
        "big",
    )

    return base64.urlsafe_b64encode(
        raw
    ).rstrip(b"=").decode("ascii")


def fingerprint(key):
    public = key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return hashlib.sha256(public).hexdigest()


def jwk(key):
    numbers = key.public_key().public_numbers()

    return {
        "kty": "RSA",
        "alg": "RS256",
        "use": "sig",
        "kid": fingerprint(key),
        "n": encode_integer(numbers.n),
        "e": encode_integer(numbers.e),
    }


@pytest.fixture(scope="module")
def keys():
    return {
        name: rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        for name in ("trusted", "rotated", "untrusted")
    }


@pytest.fixture
def provider(keys):
    return Mock(
        return_value={
            "keys": [jwk(keys["trusted"])],
        }
    )


@pytest.fixture
def transport():
    service = Mock()

    service.get.return_value = LedgerResponse(
        200,
        {"accounts": []},
    )

    return service


@pytest.fixture
def app(provider, transport):
    return create_app(
        fetch=provider,
        ledger_transport=transport,
    )


def claims():
    now = int(time.time())

    return {
        "iss": "resilience-sim-ciam",
        "sub": str(CUSTOMER),
        "aud": "banking-api",
        "iat": now,
        "exp": now + 900,
        "identity_domain": "customer",
        "roles": ["customer"],
        "sid": str(uuid4()),
        "jti": str(uuid4()),
    }


def token(
    keys,
    payload=None,
    key_name="trusted",
    kid=None,
):
    key = keys[key_name]

    return jwt.encode(
        claims() if payload is None else payload,
        key,
        algorithm="RS256",
        headers={
            "typ": "JWT",
            "kid": kid or fingerprint(key),
        },
    )


def auth(value):
    return ("authorization", "Bearer " + value)


def assert_rejected(
    app, transport, value, expected=401
):
    status, headers, payload = request(
        app,
        BASE,
        [auth(value), CORRELATION],
    )

    assert status == expected
    assert headers["cache-control"] == "no-store"
    assert payload["status"] == expected

    transport.get.assert_not_called()


def test_valid_signed_customer_token(
    app, keys, transport
):
    value = token(keys)

    status, headers, payload = request(
        app,
        BASE,
        [auth(value), CORRELATION],
    )

    assert status == 200
    assert payload == {"accounts": []}

    transport.get.assert_called_once_with(
        "accounts",
        "Bearer " + value,
        CORRELATION[1],
        account_id=None,
        query=(),
    )

    assert headers["cache-control"] == "no-store"


def test_invalid_signature(
    app, keys, transport
):
    value = token(
        keys,
        key_name="untrusted",
        kid=fingerprint(keys["trusted"]),
    )

    assert_rejected(app, transport, value)


def test_unknown_signing_key(
    app, keys, transport
):
    value = token(
        keys,
        key_name="untrusted",
    )

    assert_rejected(app, transport, value)


def test_expired_token(
    app, keys, transport
):
    payload = claims()

    payload["iat"] -= 1800
    payload["exp"] -= 1800

    assert_rejected(
        app,
        transport,
        token(keys, payload),
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("iss", "untrusted-issuer"),
        ("aud", "untrusted-audience"),
        ("aud", ["banking-api", "other-api"]),
        ("sub", ""),
        ("roles", "customer"),
    ],
)
def test_invalid_claim(
    app, keys, transport, field, value
):
    payload = claims()
    payload[field] = value

    assert_rejected(
        app,
        transport,
        token(keys, payload),
    )


@pytest.mark.parametrize(
    "field",
    [
        "iss", "sub", "aud", "iat", "exp",
        "identity_domain", "roles", "sid", "jti",
    ],
)
def test_missing_required_claim(
    app, keys, transport, field
):
    payload = claims()
    payload.pop(field)

    assert_rejected(
        app,
        transport,
        token(keys, payload),
    )


def test_workforce_domain_rejected(
    app, keys, transport
):
    payload = claims()

    payload["identity_domain"] = "workforce"
    payload["roles"] = ["workforce"]

    status, _, response = request(
        app,
        BASE,
        [auth(token(keys, payload))],
    )

    assert status in (401, 403)
    assert response["status"] == status

    transport.get.assert_not_called()


def test_symmetric_algorithm_rejected(
    app, transport
):
    value = jwt.encode(
        claims(),
        "synthetic-test-key-not-a-production-secret",
        algorithm="HS256",
        headers={
            "typ": "JWT",
            "kid": "a" * 64,
        },
    )

    assert_rejected(app, transport, value)


def test_unavailable_jwks(
    app, keys, provider, transport
):
    provider.side_effect = OSError(
        "synthetic dependency failure"
    )

    assert_problem(
        request(
            app,
            BASE,
            [auth(token(keys))],
        ),
        503,
        "SERVICE_UNAVAILABLE",
    )

    transport.get.assert_not_called()


def test_unconfigured_ledger(
    provider, keys, monkeypatch
):
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)

    app = create_app(fetch=provider)

    assert_problem(
        request(
            app,
            BASE,
            [auth(token(keys))],
        ),
        503,
        "SERVICE_UNAVAILABLE",
    )


def test_rotated_key_accepted(
    app, provider, keys, transport
):
    provider.return_value = {
        "keys": [
            jwk(keys["trusted"]),
            jwk(keys["rotated"]),
        ],
    }

    status, _, _ = request(
        app,
        BASE,
        [auth(token(keys, key_name="rotated"))],
    )

    assert status == 200

    transport.get.assert_called_once()


def test_identity_header_spoofing(
    app, keys, transport
):
    value = token(keys)

    status, _, _ = request(
        app,
        BASE,
        [
            auth(value),
            CORRELATION,
            ("x-customer-id", str(UUID(int=999))),
            ("x-user-id", str(UUID(int=999))),
            ("cookie", "synthetic-cookie"),
            ("x-forwarded-host", "untrusted.test"),
        ],
    )

    assert status == 200

    transport.get.assert_called_once_with(
        "accounts",
        "Bearer " + value,
        CORRELATION[1],
        account_id=None,
        query=(),
    )


def test_valid_balance_forwarding(
    app, keys, transport
):
    expected = {
        "account_id": str(ACCOUNT),
        "currency": "CAD",
        "posted_balance": "1250.7500",
        "reserved_balance": "250.1250",
        "available_balance": "1000.6250",
        "as_of": "2026-12-25T00:00:00Z",
    }

    transport.get.return_value = LedgerResponse(
        200,
        expected,
    )

    value = token(keys)

    status, _, payload = request(
        app,
        f"{BASE}/{ACCOUNT}/balance",
        [auth(value), CORRELATION],
    )

    assert status == 200
    assert payload == expected

    transport.get.assert_called_once_with(
        "balance",
        "Bearer " + value,
        CORRELATION[1],
        account_id=ACCOUNT,
        query=(),
    )


def test_valid_history_forwarding(
    app, keys, transport
):
    expected = {
        "postings": [],
        "next_cursor": None,
    }

    transport.get.return_value = LedgerResponse(
        200,
        expected,
    )

    value = token(keys)

    status, _, payload = request(
        app,
        f"{BASE}/{ACCOUNT}/transactions?limit=10",
        [auth(value), CORRELATION],
    )

    assert status == 200
    assert payload == expected

    transport.get.assert_called_once_with(
        "transactions",
        "Bearer " + value,
        CORRELATION[1],
        account_id=ACCOUNT,
        query=(("limit", "10"),),
    )


def test_existing_validation_customer(
    app, keys, transport
):
    status, _, _ = request(
        app,
        "/validation/customer",
        [auth(token(keys))],
    )

    assert status == 200

    transport.get.assert_not_called()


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
    app, keys, transport, roles, expected, code
):
    payload = claims()
    payload["roles"] = roles
    value = token(keys, payload)

    status, headers, response = request(
        app, BASE, [auth(value), CORRELATION]
    )

    assert status == expected
    assert headers["cache-control"] == "no-store"

    if expected == 200:
        assert response == {"accounts": []}
        transport.get.assert_called_once_with(
            "accounts",
            "Bearer " + value,
            CORRELATION[1],
            account_id=None,
            query=(),
        )
    else:
        assert response["status"] == expected
        assert response["code"] == code
        transport.get.assert_not_called()
