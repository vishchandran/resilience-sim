import hashlib
import secrets
import time
from pathlib import Path
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from application.domain.identity import (
    ACCESS_TOKEN_TTL_SECONDS,
    ISSUER,
    IdentityDomain,
)


class TokenSecurity:
    def __init__(self, private_key_path: str):
        key = serialization.load_pem_private_key(
            Path(private_key_path).read_bytes(),
            password=None,
        )

        if not isinstance(key, rsa.RSAPrivateKey):
            raise ValueError("RSA signing key required")

        if key.key_size < 2048:
            raise ValueError("Insufficient RSA key size")

        self._private_key = key
        self._public_key = key.public_key()

        public_der = self._public_key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        self.key_id = hashlib.sha256(public_der).hexdigest()

    def issue_access_token(
        self,
        subject: str,
        domain: IdentityDomain,
        roles: list[str],
        session_id: str,
    ) -> str:
        now = int(time.time())

        claims = {
            "iss": ISSUER,
            "sub": subject,
            "aud": domain.audience,
            "identity_domain": domain.value,
            "roles": roles,
            "sid": session_id,
            "jti": str(uuid4()),
            "iat": now,
            "exp": now + ACCESS_TOKEN_TTL_SECONDS,
        }

        return jwt.encode(
            claims,
            self._private_key,
            algorithm="RS256",
            headers={
                "kid": self.key_id,
                "typ": "JWT",
            },
        )

    def jwks(self) -> dict:
        public_jwk = RSAAlgorithm.to_jwk(
            self._public_key,
            as_dict=True,
        )

        public_jwk.update({
            "kid": self.key_id,
            "alg": "RS256",
            "use": "sig",
        })

        return {"keys": [public_jwk]}


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def refresh_token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
