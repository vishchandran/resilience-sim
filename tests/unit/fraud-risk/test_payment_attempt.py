"""Atomic payment attempt persistence tests."""

import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from application.domain.clearance import ScreeningIdentity
from application.infrastructure.payment_attempt import (
    persist_payment_attempt,
)
from application.infrastructure.repository import (
    RiskDataUnavailable,
)


class PaymentAttemptTests(unittest.TestCase):

    def setUp(self):
        self.cursor = Mock()

        self.identity = ScreeningIdentity(
            transaction_id=uuid4(),
            customer_id=uuid4(),
            correlation_id=uuid4(),
            product="GMT",
        )

        self.now = datetime.now(timezone.utc)
        self.amount = Decimal("600")
        self.cursor.fetchall.return_value = []

        self.cursor.fetchone.side_effect = [
            (self.now,), (uuid4(),)
        ]

    def persist(self):
        return persist_payment_attempt(
            self.cursor,
            self.identity,
            self.amount,
            "CAD",
            self.amount,
        )

    def test_new_attempt(self):
        self.assertTrue(self.persist())

    def test_customer_lock_acquired_first(self):
        self.persist()

        query = self.cursor.execute.call_args_list[0].args[0]

        self.assertIn(
            "pg_advisory_xact_lock", query
        )

    def test_existing_attempt_not_duplicated(self):
        self.cursor.fetchall.return_value = [
            (
                self.identity.customer_id,
                self.amount,
                "CAD",
                self.amount,
                "PAYMENT_ATTEMPT",
            )
        ]

        self.assertFalse(self.persist())

        self.assertFalse(any(
            "INSERT INTO risk_events" in call.args[0]
            for call in self.cursor.execute.call_args_list
        ))

    def test_conflicting_amount_holds(self):
        self.cursor.fetchall.return_value = [
            (
                self.identity.customer_id,
                Decimal("700"),
                "CAD",
                Decimal("700"),
                "PAYMENT_ATTEMPT",
            )
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.persist()

    def test_conflicting_customer_holds(self):
        self.cursor.fetchall.return_value = [
            (
                uuid4(),
                self.amount,
                "CAD",
                self.amount,
                "PAYMENT_ATTEMPT",
            )
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.persist()

    def test_event_identity_conflict_holds(self):
        self.cursor.fetchone.side_effect = [
            (self.now,), None
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.persist()


if __name__ == "__main__":
    unittest.main()
