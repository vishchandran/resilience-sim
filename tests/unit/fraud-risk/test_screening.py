"""Synthetic fraud policy boundary tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from application.domain.screening import (
    Decision,
    RiskFacts,
    evaluate,
)


class FraudScreeningTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime(
            2027, 1, 1, 12, 0, tzinfo=timezone.utc
        )
        self.facts = RiskFacts(
            aml_passed=True,
            profile_updated_at=self.now,
            risk_level="LOW",
            recent_risk_events=0,
            cumulative_exposure=Decimal("0"),
        )

    def assess(self, **changes):
        return evaluate(
            replace(self.facts, **changes),
            self.now,
        )

    def test_baseline_pass(self):
        self.assertTrue(self.assess().may_proceed)

    def test_aml_mandatory(self):
        self.assertEqual(
            self.assess(aml_passed=False).reason_code,
            "AML_NOT_PASSED",
        )

    def test_missing_profile(self):
        self.assertTrue(
            self.assess(profile_updated_at=None).refresh_required
        )

    def test_unknown_profile(self):
        self.assertEqual(
            self.assess(risk_level="UNKNOWN").decision,
            Decision.UNAVAILABLE,
        )

    def test_freshness_boundary(self):
        self.assertTrue(
            self.assess(
                profile_updated_at=self.now - timedelta(minutes=15)
            ).may_proceed
        )

    def test_stale_profile(self):
        self.assertEqual(
            self.assess(
                profile_updated_at=self.now
                - timedelta(minutes=15, seconds=1)
            ).decision,
            Decision.UNAVAILABLE,
        )

    def test_future_profile(self):
        self.assertFalse(
            self.assess(
                profile_updated_at=self.now + timedelta(seconds=1)
            ).may_proceed
        )

    def test_velocity_below_threshold(self):
        self.assertTrue(
            self.assess(recent_risk_events=2).may_proceed
        )

    def test_velocity_threshold(self):
        self.assertEqual(
            self.assess(recent_risk_events=3).reason_code,
            "VELOCITY_THRESHOLD",
        )

    def test_exposure_below_threshold(self):
        self.assertTrue(
            self.assess(
                cumulative_exposure=Decimal("1999.9999")
            ).may_proceed
        )

    def test_exposure_threshold(self):
        self.assertEqual(
            self.assess(
                cumulative_exposure=Decimal("2000.0000")
            ).reason_code,
            "EXPOSURE_THRESHOLD",
        )

    def test_active_elevated_risk(self):
        self.assertEqual(
            self.assess(
                elevated_until=self.now + timedelta(seconds=1)
            ).reason_code,
            "ELEVATED_RISK",
        )

    def test_expired_elevated_risk(self):
        self.assertTrue(
            self.assess(elevated_until=self.now).may_proceed
        )

    def test_high_risk_hold(self):
        self.assertEqual(
            self.assess(risk_level="HIGH").decision,
            Decision.REVIEW,
        )

    def test_enhanced_screening(self):
        self.assertEqual(
            self.assess(enhanced_screening=True).screening_type,
            "ENHANCED",
        )

    def test_negative_exposure_rejected(self):
        with self.assertRaises(ValueError):
            self.assess(cumulative_exposure=Decimal("-1"))

    def test_float_exposure_rejected(self):
        with self.assertRaises(ValueError):
            self.assess(cumulative_exposure=2000.0)

    def test_nonfinite_exposure_rejected(self):
        with self.assertRaises(ValueError):
            self.assess(cumulative_exposure=Decimal("NaN"))

    def test_invalid_event_count(self):
        with self.assertRaises(ValueError):
            self.assess(recent_risk_events=-1)

    def test_invalid_aml_status(self):
        with self.assertRaises(ValueError):
            self.assess(aml_passed="PASS")


if __name__ == "__main__":
    unittest.main()
