"""Current-payment exposure regression tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from application.domain.clearance import ScreeningIdentity
from application.domain.screening import (
    Decision,
    RiskFacts,
    evaluate,
)
from application.infrastructure.current_exposure import (
    include_current_payment,
)
from application.infrastructure.repository import (
    RiskDataUnavailable,
)


class CurrentExposureTests(unittest.TestCase):

    def setUp(self):
        self.cursor = Mock()

        self.identity = ScreeningIdentity(
            transaction_id=uuid4(),
            customer_id=uuid4(),
            correlation_id=uuid4(),
            product="WIRE",
        )

        self.now = datetime.now(timezone.utc)

        self.facts = RiskFacts(
            aml_passed=True,
            profile_updated_at=self.now,
            risk_level="LOW",
            recent_risk_events=1,
            cumulative_exposure=Decimal("1400"),
        )

        self.cursor.fetchall.return_value = []
        self.cursor.fetchone.return_value = (False,)

    def include(self, amount=Decimal("700")):
        return include_current_payment(
            self.cursor,
            self.identity,
            self.facts,
            self.now,
            amount,
        )

    def test_current_payment_included(self):
        result = self.include()

        self.assertEqual(
            result.cumulative_exposure,
            Decimal("2100"),
        )

    def test_current_payment_triggers_review(self):
        result = evaluate(self.include(), self.now)

        self.assertEqual(
            result.decision,
            Decision.REVIEW,
        )

        self.assertEqual(
            result.reason_code,
            "EXPOSURE_THRESHOLD",
        )

    def test_existing_event_not_double_counted(self):
        self.facts = replace(
            self.facts,
            cumulative_exposure=Decimal("2100"),
        )

        self.cursor.fetchall.return_value = [
            (
                self.identity.customer_id,
                Decimal("700"),
            )
        ]

        self.cursor.fetchone.return_value = (True,)

        self.assertEqual(
            self.include().cumulative_exposure,
            Decimal("2100"),
        )

    def test_conflicting_amount_holds(self):
        self.cursor.fetchall.return_value = [
            (
                self.identity.customer_id,
                Decimal("800"),
            )
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.include()

    def test_missing_normalization_holds(self):
        self.cursor.fetchall.return_value = [
            (self.identity.customer_id, None)
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.include()

    def test_other_customer_conflict(self):
        self.cursor.fetchall.return_value = [
            (uuid4(), Decimal("700"))
        ]

        with self.assertRaises(RiskDataUnavailable):
            self.include()

    def test_exact_decimal_preserved(self):
        result = self.include(Decimal("599.9999"))

        self.assertEqual(
            result.cumulative_exposure,
            Decimal("1999.9999"),
        )

        self.assertTrue(
            evaluate(result, self.now).may_proceed
        )

    def test_float_rejected(self):
        with self.assertRaises(ValueError):
            self.include(700.0)


if __name__ == "__main__":
    unittest.main()
