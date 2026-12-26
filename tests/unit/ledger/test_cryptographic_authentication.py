import hashlib
import json
import time

from uuid import UUID

import jwt
import pytest

from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from application.authentication import AuthenticationService
from application.api.customer_identity import CustomerIdentity
from application.domain.identity import (
    AuthenticationRejected,
    AuthorizationRejected,
    VerificationUnavailable,
)
from application.infrastructure.jwks import JWKSCache

CUSTOMER = UUID(int=1)

ISSUER = "resilience-sim-ciam"
AUDIENCE = "banking-api"

REJECTED = (
    AuthenticationRejected,
    AuthorizationRejected,
)

SECURITY_FAILURE = (
    AuthenticationRejected,
    AuthorizationRejected,
    VerificationUnavailable,
)


@pytest.fixture(scope="module")
def keys():
    return {
        name: rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        for name in ("key-a", "key-b", "untrusted")
    }


def key_fingerprint(key):
    der = key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return hashlib.sha256(der).hexdigest()


def public_jwk(key, kid):
    # Publish the fingerprint of the actual RSA public key.
    kid = key_fingerprint(key)
    value = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(
            key.public_key()
        )
    )

    value.update({
        "kid": kid,
        "use": "sig",
        "alg": "RS256",
    })

    return value


class ControlledJWKS:
    def __init__(self, keys):
        self.keys = keys
        self.active = ["key-a"]
        self.calls = 0
        self.available = True

    def __call__(self):
        self.calls += 1

        if not self.available:
            raise OSError("Synthetic JWKS outage")

        return {
            "keys": [
                public_jwk(
                    self.keys[name],
                    name,
                )
                for name in self.active
            ],
        }


class Clock:
    def __init__(self):
        self.value = 1000.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


@pytest.fixture
def provider(keys):
    return ControlledJWKS(keys)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def cache(provider, clock):
    return JWKSCache(
        provider,
        clock=clock,
        refresh_seconds=60,
        max_age_seconds=300,
        retry_seconds=5,
    )


@pytest.fixture
def adapter(cache):
    return CustomerIdentity(
        AuthenticationService(cache)
    )


def claims():
    now = int(time.time())

    return {
        "iss": ISSUER,
        "sub": str(CUSTOMER),
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 900,
        "identity_domain": "customer",
        "roles": ["customer"],
        "sid": str(UUID(int=2)),
        "jti": str(UUID(int=3)),
    }


def signed_token(
    keys,
    payload=None,
    key_name="key-a",
    kid="key-a",
    headers=None,
):
    if kid == "unknown-key":
        # Valid fingerprint, deliberately absent from JWKS.
        resolved_kid = key_fingerprint(keys["untrusted"])
    else:
        resolved_kid = key_fingerprint(keys[kid])

    header = {
        "kid": resolved_kid,
        "typ": "JWT",
    }

    if headers:
        header.update(headers)

    return jwt.encode(
        claims() if payload is None else payload,
        keys[key_name],
        algorithm="RS256",
        headers=header,
    )


def resolve(adapter, token):
    return adapter.resolve(
        ["Bearer " + token]
    )


def test_valid_signed_customer_token(adapter, keys):
    assert resolve(
        adapter, signed_token(keys)
    ) == CUSTOMER


def test_repeated_requests_use_cached_key(
    adapter, provider, keys
):
    token = signed_token(keys)

    for _ in range(20):
        assert resolve(adapter, token) == CUSTOMER

    assert provider.calls == 1


def test_invalid_signature(adapter, keys):
    token = signed_token(
        keys,
        key_name="untrusted",
        kid="key-a",
    )

    with pytest.raises(REJECTED):
        resolve(adapter, token)


def test_unknown_signing_key(adapter, keys):
    token = signed_token(
        keys,
        key_name="untrusted",
        kid="unknown-key",
    )

    with pytest.raises(SECURITY_FAILURE):
        resolve(adapter, token)


def test_expired_token(adapter, keys):
    payload = claims()
    now = int(time.time())

    payload["iat"] = now - 1800
    payload["exp"] = now - 900

    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(keys, payload),
        )


def test_future_issued_token(adapter, keys):
    payload = claims()

    payload["iat"] = int(time.time()) + 600
    payload["exp"] = payload["iat"] + 900

    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(keys, payload),
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("iss", "untrusted-issuer"),
        ("aud", "workforce-api"),
        ("aud", ["banking-api", "other-api"]),
        ("identity_domain", "workforce"),
        ("identity_domain", "unknown"),
        ("sub", "not-a-uuid"),
        ("sub", str(UUID(int=0))),
    ],
)
def test_invalid_identity_claims(
    adapter, keys, field, value
):
    payload = claims()
    payload[field] = value

    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(keys, payload),
        )


@pytest.mark.parametrize(
    "field",
    [
        "iss",
        "sub",
        "aud",
        "iat",
        "exp",
        "identity_domain",
        "roles",
        "sid",
        "jti",
    ],
)
def test_missing_required_claim(
    adapter, keys, field
):
    payload = claims()
    del payload[field]

    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(keys, payload),
        )


def test_workforce_token_rejected(adapter, keys):
    payload = claims()

    payload.update({
        "identity_domain": "workforce",
        "aud": "workforce-api",
        "roles": ["operator"],
    })

    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(keys, payload),
        )


def test_unsigned_token_rejected(adapter):
    token = jwt.encode(
        claims(),
        key="",
        algorithm="none",
        headers={"kid": "key-a"},
    )

    with pytest.raises(REJECTED):
        resolve(adapter, token)


def test_symmetric_algorithm_rejected(adapter):
    token = jwt.encode(
        claims(),
        key=b"x" * 32,
        algorithm="HS256",
        headers={"kid": "key-a"},
    )

    with pytest.raises(REJECTED):
        resolve(adapter, token)


@pytest.mark.parametrize(
    "header",
    [
        {"jku": "https://invalid.example/jwks"},
        {"x5u": "https://invalid.example/certificate"},
        {"jwk": {"kty": "RSA"}},
        {"x5c": ["untrusted"]},
        {"crit": ["unsupported"]},
        {"typ": "unexpected"},
    ],
)
def test_untrusted_token_headers(
    adapter, keys, header
):
    with pytest.raises(REJECTED):
        resolve(
            adapter,
            signed_token(
                keys,
                headers=header,
            ),
        )


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        "a.b.c",
        "invalid.payload.signature",
    ],
)
def test_malformed_token(adapter, token):
    with pytest.raises(REJECTED):
        resolve(adapter, token)


def test_initial_jwks_outage(
    adapter, provider, keys
):
    provider.available = False

    with pytest.raises(VerificationUnavailable):
        resolve(adapter, signed_token(keys))


def test_cached_key_during_temporary_outage(
    adapter, provider, clock, keys
):
    token = signed_token(keys)

    assert resolve(adapter, token) == CUSTOMER

    provider.available = False
    clock.advance(61)

    assert resolve(adapter, token) == CUSTOMER


def test_expired_cache_fails_closed(
    adapter, provider, clock, keys
):
    token = signed_token(keys)

    assert resolve(adapter, token) == CUSTOMER

    provider.available = False
    clock.advance(301)

    with pytest.raises(VerificationUnavailable):
        resolve(adapter, token)


def test_key_rotation(
    adapter, provider, clock, keys
):
    assert resolve(
        adapter,
        signed_token(keys),
    ) == CUSTOMER

    provider.active = ["key-a", "key-b"]
    clock.advance(61)

    rotated = signed_token(
        keys,
        key_name="key-b",
        kid="key-b",
    )

    assert resolve(adapter, rotated) == CUSTOMER

    assert provider.calls >= 2


def test_retired_key_rejected_after_refresh(
    adapter, provider, clock, keys
):
    original = signed_token(keys)

    assert resolve(
        adapter, original
    ) == CUSTOMER

    provider.active = ["key-b"]
    clock.advance(61)

    rotated = signed_token(
        keys,
        key_name="key-b",
        kid="key-b",
    )

    assert resolve(adapter, rotated) == CUSTOMER

    with pytest.raises(SECURITY_FAILURE):
        resolve(adapter, original)


def test_jwks_recovery(
    adapter, provider, clock, keys
):
    provider.available = False

    with pytest.raises(VerificationUnavailable):
        resolve(adapter, signed_token(keys))

    provider.available = True
    clock.advance(6)

    assert resolve(
        adapter,
        signed_token(keys),
    ) == CUSTOMER


def test_verified_subject_controls_identity(
    adapter, keys
):
    payload = claims()
    other = UUID(int=99)

    payload["sub"] = str(other)

    assert resolve(
        adapter,
        signed_token(keys, payload),
    ) == other


@pytest.mark.parametrize(
    "relative",
    [
        "authentication.py",
        "domain/identity.py",
        "infrastructure/jwks.py",
        "infrastructure/transport.py",
    ],
)
def test_gateway_security_source_parity(relative):
    from pathlib import Path

    gateway = (
        Path("services/api-gateway/application")
        / relative
    )

    ledger = (
        Path("services/ledger/application")
        / relative
    )

    assert gateway.read_bytes() == ledger.read_bytes()


def test_jwks_public_key_fingerprint_binding(keys):
    entry = public_jwk(keys["key-a"], "key-a")

    assert entry["kid"] == key_fingerprint(
        keys["key-a"]
    )

    parsed = JWKSCache._parse({"keys": [entry]})

    assert set(parsed) == {entry["kid"]}

    assert (
        parsed[entry["kid"]].public_numbers()
        == keys["key-a"].public_key().public_numbers()
    )


def test_jwks_fingerprint_mismatch_rejected(keys):
    entry = public_jwk(keys["key-a"], "key-a")

    entry["kid"] = key_fingerprint(keys["key-b"])

    with pytest.raises(
        ValueError,
        match="Signing-key identifier mismatch",
    ):
        JWKSCache._parse({"keys": [entry]})


def test_jwks_duplicate_key_rejected(keys):
    entry = public_jwk(keys["key-a"], "key-a")

    with pytest.raises(
        ValueError,
        match="Untrusted signing-key metadata",
    ):
        JWKSCache._parse({
            "keys": [entry, dict(entry)]
        })


@pytest.mark.parametrize(
    "field",
    ["d", "p", "q", "dp", "dq", "qi", "oth"],
)
def test_jwks_private_key_fields_rejected(keys, field):
    entry = public_jwk(keys["key-a"], "key-a")

    entry[field] = "synthetic-private-material"

    with pytest.raises(
        ValueError,
        match="Untrusted signing-key metadata",
    ):
        JWKSCache._parse({"keys": [entry]})
