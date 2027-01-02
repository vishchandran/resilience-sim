"""Elevated-risk persistence contract tests."""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from uuid import uuid4

from application.domain.screening import Decision, FraudResult
from application.infrastructure.profile_repository import (
    persist_elevation,
)


class ProfileRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.cursor = Mock()
        self.customer = uuid4()
        self.now = datetime(
            2027, 1, 1, 12, 0, tzinfo=timezone.utc
        )

    def persist(self, decision, reason):
        result = FraudResult(
            decision=decision,
            reason_code=reason,
            screening_type="ENHANCED",
        )

        return persist_elevation(
            self.cursor,
            self.customer,
            result,
        )

    def test_velocity_elevation(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.customer,),
        ]

        self.assertTrue(
            self.persist(
                Decision.REVIEW,
                "VELOCITY_THRESHOLD",
            )
        )

    def test_exposure_elevation(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.customer,),
        ]

        self.assertTrue(
            self.persist(
                Decision.REVIEW,
                "EXPOSURE_THRESHOLD",
            )
        )

    def test_expiry_24_hours(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.customer,),
        ]

        self.persist(
            Decision.REVIEW,
            "VELOCITY_THRESHOLD",
        )

        expiry = self.now + timedelta(hours=24)

        query, params = (
            self.cursor.execute.call_args_list[-1].args
        )

        self.assertEqual(
            params,
            (expiry, expiry, self.customer, expiry),
        )
        self.assertIn("GREATEST", query)
        self.assertNotIn("updated_at", query)

    def test_existing_flag_not_self_extended(self):
        self.assertFalse(
            self.persist(
                Decision.REVIEW,
                "ELEVATED_RISK",
            )
        )
        self.cursor.execute.assert_not_called()

    def test_pass_does_not_elevate(self):
        self.assertFalse(
            self.persist(
                Decision.PASS,
                "FRAUD_CLEAR",
            )
        )
        self.cursor.execute.assert_not_called()

    def test_unavailable_does_not_elevate(self):
        self.assertFalse(
            self.persist(
                Decision.UNAVAILABLE,
                "PROFILE_UNAVAILABLE",
            )
        )
        self.cursor.execute.assert_not_called()

    def test_no_profile_update(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            None,
        ]

        self.assertFalse(
            self.persist(
                Decision.REVIEW,
                "VELOCITY_THRESHOLD",
            )
        )


if __name__ == "__main__":
    unittest.main()
