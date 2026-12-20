import hashlib
import time
from concurrent.futures import ThreadPoolExecutor

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

from application.authentication import AuthenticationService
from application.domain.identity import (
    AuthenticationRejected,
    AuthorizationRejected,
    IdentityDomain,
    VerificationUnavailable,
)
from application.infrastructure.jwks import JWKSCache
from application.infrastructure.transport import JWKSFetcher
from application.factory import create_app


class Clock:
    def __init__(self):
        self.value = 0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


class SigningKey:
    def __init__(self):
        self.private = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        public = self.private.public_key()

        der = public.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        self.kid = hashlib.sha256(der).hexdigest()

        self.jwk = RSAAlgorithm.to_jwk(
            public,
            as_dict=True,
        )

        self.jwk.update({
            "kid": self.kid,
            "alg": "RS256",
            "use": "sig",
        })

    def token(self, **changes):
        now = int(time.time())

        claims = {
            "iss": "resilience-sim-ciam",
            "sub": "customer-001",
            "aud": "banking-api",
            "identity_domain": "customer",
            "roles": ["customer"],
            "sid": "session-001",
            "jti": "token-001",
            "iat": now,
            "exp": now + 900,
        }

        claims.update(changes)

        return jwt.encode(
            claims,
            self.private,
            algorithm="RS256",
            headers={"kid": self.kid, "typ": "JWT"},
        )


class Source:
    def __init__(self, keys):
        self.keys = keys
        self.calls = 0
        self.unavailable = False

    def __call__(self):
        self.calls += 1

        if self.unavailable:
            raise ConnectionError("Simulated CIAM outage")

        return {"keys": self.keys}


@pytest.fixture(scope="module")
def signing_key():
    return SigningKey()


@pytest.fixture
def setup(signing_key):
    clock = Clock()
    source = Source([signing_key.jwk])
    cache = JWKSCache(source, clock=clock)

    return clock, source, cache, AuthenticationService(cache)


def test_valid_customer(signing_key, setup):
    _, _, _, auth = setup

    principal = auth.authenticate(
        signing_key.token(),
        IdentityDomain.CUSTOMER,
        ("customer",),
    )

    assert principal.subject == "customer-001"


def test_valid_workforce(signing_key, setup):
    _, _, _, auth = setup

    token = signing_key.token(
        aud="workforce-api",
        identity_domain="workforce",
        roles=["operator"],
    )

    assert auth.authenticate(
        token,
        IdentityDomain.WORKFORCE,
        ("operator",),
    ).domain == IdentityDomain.WORKFORCE


@pytest.mark.parametrize("changes", [
    {"iss": "untrusted-issuer"},
    {"aud": "untrusted-audience"},
    {"aud": ["banking-api", "workforce-api"]},
    {"identity_domain": "workforce"},
    {"roles": "customer"},
    {"roles": [123]},
    {"sub": ""},
    {"sid": ""},
    {"jti": ""},
])
def test_invalid_claims(signing_key, setup, changes):
    _, _, _, auth = setup

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(**changes),
            IdentityDomain.CUSTOMER,
        )


def test_expired_token(signing_key, setup):
    _, _, _, auth = setup
    now = int(time.time())

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(
                iat=now - 901,
                exp=now - 1,
            ),
            IdentityDomain.CUSTOMER,
        )


def test_excessive_lifetime(signing_key, setup):
    _, _, _, auth = setup

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(
                exp=int(time.time()) + 1800,
            ),
            IdentityDomain.CUSTOMER,
        )


def test_future_token(signing_key, setup):
    _, _, _, auth = setup
    now = int(time.time())

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(
                iat=now + 60,
                exp=now + 960,
            ),
            IdentityDomain.CUSTOMER,
        )


def test_cross_domain(signing_key, setup):
    _, _, _, auth = setup

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(),
            IdentityDomain.WORKFORCE,
        )


def test_missing_role(signing_key, setup):
    _, _, _, auth = setup

    with pytest.raises(AuthorizationRejected):
        auth.authenticate(
            signing_key.token(roles=[]),
            IdentityDomain.CUSTOMER,
            ("customer",),
        )


def test_invalid_signature(signing_key, setup):
    _, _, _, auth = setup

    attacker = SigningKey()

    claims = jwt.decode(
        signing_key.token(),
        options={"verify_signature": False},
    )

    forged = jwt.encode(
        claims,
        attacker.private,
        algorithm="RS256",
        headers={"kid": signing_key.kid, "typ": "JWT"},
    )

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            forged,
            IdentityDomain.CUSTOMER,
        )


@pytest.mark.parametrize("token", [
    "",
    "invalid-token",
    "x" * 8193,
])
def test_invalid_token_format(setup, token):
    _, _, _, auth = setup

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            token,
            IdentityDomain.CUSTOMER,
        )


def test_cache_reuse(signing_key, setup):
    _, source, _, auth = setup

    token = signing_key.token()

    for _ in range(20):
        auth.authenticate(token, IdentityDomain.CUSTOMER)

    assert source.calls == 1


def test_periodic_refresh(signing_key, setup):
    clock, source, cache, _ = setup

    cache.get(signing_key.kid)
    clock.advance(60)
    cache.get(signing_key.kid)

    assert source.calls == 2


def test_ciam_outage_cached_keys(signing_key, setup):
    clock, source, cache, _ = setup

    cache.get(signing_key.kid)
    source.unavailable = True
    clock.advance(61)

    assert cache.get(signing_key.kid) is not None
    assert cache.ready()


def test_expired_cache(signing_key, setup):
    clock, source, cache, _ = setup

    cache.get(signing_key.kid)
    source.unavailable = True
    clock.advance(300)

    with pytest.raises(VerificationUnavailable):
        cache.get(signing_key.kid)

    assert not cache.ready()


def test_cold_start_outage(signing_key, setup):
    _, source, cache, _ = setup

    source.unavailable = True

    with pytest.raises(VerificationUnavailable):
        cache.get(signing_key.kid)


def test_unknown_key_refresh_bounded(signing_key, setup):
    clock, source, cache, _ = setup

    cache.get(signing_key.kid)
    clock.advance(5)

    for index in range(20):
        with pytest.raises(AuthenticationRejected):
            cache.get(f"{index:064x}")

    assert source.calls == 2


def test_concurrent_refresh(signing_key, setup):
    _, source, cache, _ = setup

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(
            lambda _: cache.get(signing_key.kid),
            range(40),
        ))

    assert len(results) == 40
    assert source.calls == 1


def test_overlapping_key_rotation(signing_key, setup):
    clock, source, _, auth = setup

    replacement = SigningKey()

    auth.authenticate(
        signing_key.token(),
        IdentityDomain.CUSTOMER,
    )

    source.keys = [signing_key.jwk, replacement.jwk]
    clock.advance(5)

    auth.authenticate(
        replacement.token(),
        IdentityDomain.CUSTOMER,
    )

    auth.authenticate(
        signing_key.token(),
        IdentityDomain.CUSTOMER,
    )

    source.keys = [replacement.jwk]
    clock.advance(60)

    auth.authenticate(
        replacement.token(),
        IdentityDomain.CUSTOMER,
    )

    with pytest.raises(AuthenticationRejected):
        auth.authenticate(
            signing_key.token(),
            IdentityDomain.CUSTOMER,
        )


@pytest.mark.parametrize("changes", [
    {"kid": "a" * 64},
    {"alg": "HS256"},
    {"use": "enc"},
    {"d": "private-material"},
])
def test_invalid_jwks_preserves_trusted_cache(
    signing_key, setup, changes
):
    clock, source, cache, _ = setup

    original = cache.get(signing_key.kid)

    source.keys = [
        {**signing_key.jwk, **changes}
    ]

    clock.advance(60)

    assert cache.get(signing_key.kid) is original


def test_duplicate_jwks_rejected(signing_key):
    source = Source([signing_key.jwk, signing_key.jwk])
    cache = JWKSCache(source)

    assert not cache.ready()


@pytest.mark.parametrize("origin", [
    "http://ciam.test",
    "https://user:password@ciam.test",
    "https://ciam.test/other",
    "https://ciam.test?other=true",
])
def test_untrusted_origin_rejected(origin):
    with pytest.raises(ValueError):
        JWKSFetcher(origin)


def test_gateway_http_boundary(signing_key):
    source = Source([signing_key.jwk])

    with TestClient(create_app(source)) as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 200

        assert client.get(
            "/validation/customer"
        ).status_code == 401

        headers = {
            "Authorization": f"Bearer {signing_key.token()}"
        }

        assert client.get(
            "/validation/customer",
            headers=headers,
        ).status_code == 200

        assert client.get(
            "/validation/workforce",
            headers=headers,
        ).status_code == 401

        headers = {
            "Authorization":
                f"Bearer {signing_key.token(roles=[])}"
        }

        assert client.get(
            "/validation/customer",
            headers=headers,
        ).status_code == 403

        assert client.get("/docs").status_code == 404


def test_gateway_unavailable(signing_key):
    source = Source([signing_key.jwk])
    source.unavailable = True

    with TestClient(create_app(source)) as client:
        assert client.get("/health/ready").status_code == 503

        response = client.get(
            "/validation/customer",
            headers={
                "Authorization":
                    f"Bearer {signing_key.token()}"
            },
        )

        assert response.status_code == 503
