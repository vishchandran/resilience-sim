import tempfile
import unittest
from pathlib import Path

from application.infrastructure.database import connection_arguments


class DatabaseConfigurationTests(unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        root = Path(self.directory.name)
        secret = root / "db-secret"
        secret.write_text("synthetic-test-value")
        ca = root / "ca.pem"
        ca.write_text("synthetic-certificate-placeholder")

        self.env = {
            "COMPLIANCE_DB_USERNAME": "compliance_app",
            "COMPLIANCE_DB_HOST": "compliance-db",
            "COMPLIANCE_DB_NAME": "compliance",
            "COMPLIANCE_DB_PASSWORD_FILE": str(secret),
            "COMPLIANCE_DB_CA_FILE": str(ca),
        }

    def test_verified_tls_required(self):
        args = connection_arguments(self.env)
        self.assertEqual(args["sslmode"], "verify-full")

    def test_write_capable_configuration(self):
        args = connection_arguments(self.env)
        self.assertNotIn(
            "default_transaction_read_only=on",
            args["options"],
        )

    def test_privileged_identity_rejected(self):
        self.env["COMPLIANCE_DB_USERNAME"] = "postgres"
        with self.assertRaises(ValueError):
            connection_arguments(self.env)

    def test_missing_ca_rejected(self):
        del self.env["COMPLIANCE_DB_CA_FILE"]
        with self.assertRaises(ValueError):
            connection_arguments(self.env)

    def test_unpaired_client_certificate_rejected(self):
        self.env["COMPLIANCE_DB_CLIENT_CERT_FILE"] = "unused"
        with self.assertRaises(ValueError):
            connection_arguments(self.env)

    def test_invalid_port_rejected(self):
        self.env["COMPLIANCE_DB_PORT"] = "65536"
        with self.assertRaises(ValueError):
            connection_arguments(self.env)

    def test_bounded_connection(self):
        args = connection_arguments(self.env)
        self.assertEqual(args["connect_timeout"], 3)
        self.assertIn("statement_timeout=3000", args["options"])
        self.assertIn("lock_timeout=2000", args["options"])
