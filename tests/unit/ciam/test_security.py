import tempfile
import unittest
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from application.domain.identity import IdentityDomain, ISSUER
from application.infrastructure.passwords import (
    AuthenticationCapacityError,
    PasswordSecurity,
)
from application.infrastructure.tokens import (
    TokenSecurity,
    generate_refresh_token,
    refresh_token_digest,
)


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.key_path = Path(cls.directory.name) / "signing.pem"

        key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        cls.key_path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )

        cls.tokens = TokenSecurity(str(cls.key_path))
        cls.passwords = PasswordSecurity()

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def decode(self, token, audience):
        public_key = RSAAlgorithm.from_jwk(
            self.tokens.jwks()["keys"][0]
        )

        return jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=ISSUER,
        )

    def test_password_hash_and_verification(self):
        password = generate_refresh_token()
        encoded = self.passwords.hash(password)

        self.assertTrue(encoded.startswith("$argon2id$"))
        self.assertIn("m=19456,t=2,p=1", encoded)
        self.assertNotIn(password, encoded)
        self.assertTrue(self.passwords.verify(encoded, password))
        self.assertFalse(self.passwords.needs_rehash(encoded))

    def test_invalid_password_rejected(self):
        encoded = self.passwords.hash(generate_refresh_token())
        self.assertFalse(
            self.passwords.verify(encoded, generate_refresh_token())
        )

    def test_unique_password_salts(self):
        password = generate_refresh_token()
        self.assertNotEqual(
            self.passwords.hash(password),
            self.passwords.hash(password),
        )

    def test_hashing_capacity_limit(self):
        self.assertTrue(
            self.passwords._capacity.acquire(blocking=False)
        )
        try:
            with self.assertRaises(AuthenticationCapacityError):
                self.passwords.hash(generate_refresh_token())
        finally:
            self.passwords._capacity.release()

    def test_customer_token(self):
        token = self.tokens.issue_access_token(
            "customer-001",
            IdentityDomain.CUSTOMER,
            ["customer"],
            "session-001",
        )

        claims = self.decode(token, "banking-api")

        self.assertEqual(claims["sub"], "customer-001")
        self.assertEqual(claims["identity_domain"], "customer")
        self.assertEqual(claims["exp"] - claims["iat"], 900)

    def test_workforce_token(self):
        token = self.tokens.issue_access_token(
            "employee-001",
            IdentityDomain.WORKFORCE,
            ["operator"],
            "session-002",
        )

        claims = self.decode(token, "workforce-api")

        self.assertEqual(claims["identity_domain"], "workforce")
        self.assertEqual(claims["roles"], ["operator"])

    def test_cross_domain_rejection(self):
        token = self.tokens.issue_access_token(
            "customer-001",
            IdentityDomain.CUSTOMER,
            ["customer"],
            "session-001",
        )

        with self.assertRaises(jwt.InvalidAudienceError):
            self.decode(token, "workforce-api")

    def test_jwks_contains_no_private_key(self):
        key = self.tokens.jwks()["keys"][0]

        self.assertEqual(key["kty"], "RSA")
        self.assertEqual(key["alg"], "RS256")
        self.assertEqual(key["use"], "sig")

        for field in ("d", "p", "q", "dp", "dq", "qi"):
            self.assertNotIn(field, key)

    def test_signing_key_identifier_stable(self):
        reloaded = TokenSecurity(str(self.key_path))
        self.assertEqual(self.tokens.key_id, reloaded.key_id)

    def test_refresh_token_security(self):
        first = generate_refresh_token()
        second = generate_refresh_token()

        self.assertNotEqual(first, second)
        self.assertEqual(len(refresh_token_digest(first)), 64)
        self.assertNotEqual(first, refresh_token_digest(first))
        self.assertEqual(
            refresh_token_digest(first),
            refresh_token_digest(first),
        )


if __name__ == "__main__":
    unittest.main()
