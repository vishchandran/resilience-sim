import hashlib
import json
import re
import threading
import time

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from application.domain.identity import (
    AuthenticationRejected,
    VerificationUnavailable,
)


KEY_ID = re.compile(r"^[a-f0-9]{64}$")


class JWKSCache:
    def __init__(
        self,
        fetch,
        clock=time.monotonic,
        refresh_seconds=60,
        max_age_seconds=300,
        retry_seconds=5,
    ):
        if not 0 < retry_seconds <= refresh_seconds < max_age_seconds:
            raise ValueError("Invalid JWKS cache policy")

        self._fetch = fetch
        self._clock = clock
        self._refresh_seconds = refresh_seconds
        self._max_age_seconds = max_age_seconds
        self._retry_seconds = retry_seconds

        self._keys = {}
        self._last_success = None
        self._last_attempt = None
        self._lock = threading.Lock()

    @staticmethod
    def _parse(document):
        if not isinstance(document, dict):
            raise ValueError("Invalid JWKS")

        entries = document.get("keys")

        if not isinstance(entries, list) or not 1 <= len(entries) <= 8:
            raise ValueError("Invalid signing-key inventory")

        keys = {}

        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Invalid signing key")

            kid = entry.get("kid")

            if (
                not isinstance(kid, str)
                or not KEY_ID.fullmatch(kid)
                or kid in keys
                or entry.get("kty") != "RSA"
                or entry.get("alg") != "RS256"
                or entry.get("use") != "sig"
                or any(
                    field in entry
                    for field in (
                        "d", "p", "q", "dp", "dq", "qi", "oth"
                    )
                )
            ):
                raise ValueError("Untrusted signing-key metadata")

            key = RSAAlgorithm.from_jwk(json.dumps(entry))

            if (
                not isinstance(key, rsa.RSAPublicKey)
                or not 2048 <= key.key_size <= 4096
            ):
                raise ValueError("Invalid RSA verification key")

            der = key.public_bytes(
                serialization.Encoding.DER,
                serialization.PublicFormat.SubjectPublicKeyInfo,
            )

            if hashlib.sha256(der).hexdigest() != kid:
                raise ValueError("Signing-key identifier mismatch")

            keys[kid] = key

        return keys

    def _refresh_locked(self):
        now = self._clock()

        if (
            self._last_attempt is not None
            and now - self._last_attempt < self._retry_seconds
        ):
            return False

        self._last_attempt = now

        try:
            replacement = self._parse(self._fetch())
        except Exception:
            return False

        self._keys = replacement
        self._last_success = self._clock()

        return True

    def _usable_locked(self):
        return (
            self._last_success is not None
            and self._clock() - self._last_success
            < self._max_age_seconds
        )

    def get(self, kid):
        if not isinstance(kid, str) or not KEY_ID.fullmatch(kid):
            raise AuthenticationRejected("Invalid signing-key identifier")

        with self._lock:
            refresh_due = (
                self._last_success is None
                or self._clock() - self._last_success
                >= self._refresh_seconds
                or kid not in self._keys
            )

            if refresh_due:
                self._refresh_locked()

            if not self._usable_locked():
                raise VerificationUnavailable(
                    "Trusted verification keys unavailable"
                )

            if kid not in self._keys:
                raise AuthenticationRejected("Unknown signing key")

            return self._keys[kid]

    def ready(self):
        with self._lock:
            if (
                self._last_success is None
                or self._clock() - self._last_success
                >= self._refresh_seconds
            ):
                self._refresh_locked()

            return self._usable_locked()
