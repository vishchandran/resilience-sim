"""Risk event validation and ingestion contract tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from application.domain.events import RiskEvent
from application.infrastructure.event_repository import (
    EventConflict,
    record_event,
)


class RiskEventTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime(
            2027, 1, 1, 12, 0, tzinfo=timezone.utc
        )

        self.event = RiskEvent(
            event_id=uuid4(),
            customer_id=uuid4(),
            transaction_id=uuid4(),
            product="GMT",
            amount=Decimal("100.0000"),
            currency="CAD",
            event_type="PAYMENT_ATTEMPT",
            occurred_at=self.now,
            normalized_exposure=Decimal("100.0000"),
        )

        self.connection = MagicMock()
        self.cursor = (
            self.connection.cursor.return_value
            .__enter__.return_value
        )

        self.cursor.fetchall.return_value = []

    def test_gmt_event(self):
        self.assertEqual(self.event.product, "GMT")

    def test_wire_event(self):
        self.assertEqual(
            replace(self.event, product="WIRE").product,
            "WIRE",
        )

    def test_invalid_product(self):
        with self.assertRaises(ValueError):
            replace(self.event, product="OTHER")

    def test_invalid_currency(self):
        with self.assertRaises(ValueError):
            replace(self.event, currency="cad")

    def test_invalid_event_type(self):
        with self.assertRaises(ValueError):
            replace(self.event, event_type="UNKNOWN")

    def test_float_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.event, amount=100.0)

    def test_negative_exposure_rejected(self):
        with self.assertRaises(ValueError):
            replace(
                self.event,
                normalized_exposure=Decimal("-1"),
            )

    def test_excess_precision_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.event, amount=Decimal("1.00001"))

    def test_new_event(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.event.event_id,),
            None,
            (self.event.event_id,),
        ]

        self.assertTrue(
            record_event(self.connection, self.event)
        )

    def test_duplicate_event(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            None,
            tuple(vars(self.event).values()),
        ]

        self.assertFalse(
            record_event(self.connection, self.event)
        )

    def test_conflicting_event(self):
        changed = replace(
            self.event,
            amount=Decimal("200"),
        )

        self.cursor.fetchone.side_effect = [
            (self.now,),
            None,
            tuple(vars(changed).values()),
        ]

        with self.assertRaises(EventConflict):
            record_event(self.connection, self.event)

    def test_conflicting_timestamp(self):
        changed = replace(
            self.event,
            occurred_at=self.now - timedelta(seconds=10),
        )

        self.cursor.fetchone.side_effect = [
            (self.now,),
            None,
            tuple(vars(changed).values()),
        ]

        with self.assertRaises(EventConflict):
            record_event(self.connection, self.event)

    def test_late_payment_attempt_deduplicated(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.event.event_id,),
            None,
        ]

        self.cursor.fetchall.return_value = [
            (
                self.event.customer_id,
                self.event.amount,
                self.event.currency,
                self.event.normalized_exposure,
                "PAYMENT_ATTEMPT",
            )
        ]

        self.assertFalse(
            record_event(self.connection, self.event)
        )

        queries = [
            call.args[0]
            for call in self.cursor.execute.call_args_list
        ]

        self.assertTrue(any(
            "INSERT INTO risk_event_receipts" in query
            for query in queries
        ))

        self.assertFalse(any(
            "INSERT INTO risk_events" in query
            for query in queries
        ))

    def test_conflicting_late_attempt_rejected(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.event.event_id,),
            None,
        ]

        self.cursor.fetchall.return_value = [
            (
                self.event.customer_id,
                Decimal("200"),
                self.event.currency,
                Decimal("200"),
                "PAYMENT_ATTEMPT",
            )
        ]

        with self.assertRaises(EventConflict):
            record_event(self.connection, self.event)

    def test_future_duplicate_rejected(self):
        self.cursor.fetchone.return_value = (self.now,)

        future = replace(
            self.event,
            occurred_at=self.now + timedelta(seconds=1),
        )

        with self.assertRaises(ValueError):
            record_event(self.connection, future)

        self.cursor.fetchall.assert_not_called()

    def test_internal_event_identity_conflict(self):
        changed = replace(
            self.event,
            occurred_at=self.now - timedelta(seconds=1),
        )

        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.event.event_id,),
            tuple(vars(changed).values()),
        ]

        with self.assertRaises(EventConflict):
            record_event(self.connection, self.event)

    def test_future_event(self):
        event = replace(
            self.event,
            occurred_at=self.now + timedelta(seconds=1),
        )

        self.cursor.fetchone.return_value = (self.now,)

        with self.assertRaises(ValueError):
            record_event(self.connection, event)


if __name__ == "__main__":
    unittest.main()
