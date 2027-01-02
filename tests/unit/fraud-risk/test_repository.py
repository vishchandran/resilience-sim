"""Risk repository contract tests."""

import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from application.infrastructure.repository import (
    RiskDataUnavailable,
    load_risk_facts,
)


class RiskRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.customer = uuid4()
        self.now = datetime(
            2027, 1, 1, 12, 0, tzinfo=timezone.utc
        )
        self.cursor = Mock()

    def load(self, responses):
        self.cursor.fetchone.side_effect = responses
        return load_risk_facts(
            self.cursor,
            self.customer,
            aml_passed=True,
        )

    def test_missing_profile(self):
        _, facts = self.load([(self.now,), None])
        self.assertEqual(facts.risk_level, "UNKNOWN")
        self.assertIsNone(facts.profile_updated_at)

    def test_consolidated_snapshot(self):
        now, facts = self.load([
            (self.now,),
            ("LOW", self.now, None),
            (3,),
            (Decimal("2000.0000"), 0),
        ])

        self.assertEqual(now, self.now)
        self.assertEqual(facts.recent_risk_events, 3)
        self.assertEqual(
            facts.cumulative_exposure,
            Decimal("2000.0000"),
        )

    def test_missing_normalization_holds(self):
        with self.assertRaises(RiskDataUnavailable):
            self.load([
                (self.now,),
                ("LOW", self.now, None),
                (1,),
                (Decimal("100"), 1),
            ])

    def test_elevated_expiry_preserved(self):
        expiry = self.now + timedelta(hours=24)

        _, facts = self.load([
            (self.now,),
            ("MEDIUM", self.now, expiry),
            (1,),
            (Decimal("100"), 0),
        ])

        self.assertEqual(facts.elevated_until, expiry)

    def test_database_clock_and_windows(self):
        self.load([
            (self.now,),
            ("LOW", self.now, None),
            (0,),
            (Decimal("0"), 0),
        ])

        calls = self.cursor.execute.call_args_list

        self.assertIn(
            "pg_advisory_xact_lock",
            calls[0].args[0],
        )

        self.assertIn(
            "clock_timestamp()",
            calls[1].args[0],
        )

        self.assertEqual(
            calls[3].args[1],
            (
                self.customer,
                self.now - timedelta(minutes=10),
                self.now,
            ),
        )

        self.assertEqual(
            calls[4].args[1],
            (
                self.customer,
                self.now - timedelta(hours=24),
                self.now,
            ),
        )

    def test_cross_product_queries(self):
        self.load([
            (self.now,),
            ("LOW", self.now, None),
            (2,),
            (Decimal("1500"), 0),
        ])

        calls = self.cursor.execute.call_args_list

        for index in (3, 4):
            query = calls[index].args[0].lower()
            self.assertNotIn("product =", query)


if __name__ == "__main__":
    unittest.main()
