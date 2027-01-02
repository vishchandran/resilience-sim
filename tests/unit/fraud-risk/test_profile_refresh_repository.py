"""Trusted profile persistence regression tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
)
from application.infrastructure.profile_refresh_repository import (
    persist_observation,
)


class ProfileRefreshRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.customer = uuid4()
        self.now = datetime.now(timezone.utc)

        self.observation = ProfileObservation(
            customer_id=self.customer,
            risk_level="LOW",
            observed_at=self.now,
            source_version=2,
        )

        self.cursor = MagicMock()

        self.cursor.fetchone.side_effect = [
            (self.now,),
            (self.customer,),
        ]

    def test_current_observation_persisted(self):
        self.assertTrue(
            persist_observation(
                self.cursor,
                self.customer,
                self.observation,
            )
        )

    def test_other_customer_rejected(self):
        with self.assertRaises(ProfileUnavailable):
            persist_observation(
                self.cursor,
                uuid4(),
                self.observation,
            )

        self.cursor.execute.assert_not_called()

    def test_stale_observation_rejected(self):
        observation = replace(
            self.observation,
            observed_at=self.now - timedelta(minutes=16),
        )

        with self.assertRaises(ProfileUnavailable):
            persist_observation(
                self.cursor,
                self.customer,
                observation,
            )

        self.assertEqual(
            self.cursor.execute.call_count, 2
        )

    def test_future_observation_rejected(self):
        observation = replace(
            self.observation,
            observed_at=self.now + timedelta(seconds=1),
        )

        with self.assertRaises(ProfileUnavailable):
            persist_observation(
                self.cursor,
                self.customer,
                observation,
            )

    def test_freshness_boundary(self):
        observation = replace(
            self.observation,
            observed_at=self.now - timedelta(minutes=15),
        )

        self.assertTrue(
            persist_observation(
                self.cursor,
                self.customer,
                observation,
            )
        )

    def test_nonadvancing_observation_rejected(self):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            None,
        ]

        with self.assertRaises(ProfileUnavailable):
            persist_observation(
                self.cursor,
                self.customer,
                self.observation,
            )

    def test_original_timestamp_persisted(self):
        persist_observation(
            self.cursor,
            self.customer,
            self.observation,
        )

        args = self.cursor.execute.call_args.args[1]

        self.assertEqual(
            args[2],
            self.observation.observed_at,
        )

    def test_elevated_risk_not_overwritten(self):
        persist_observation(
            self.cursor,
            self.customer,
            self.observation,
        )

        sql = self.cursor.execute.call_args.args[0]

        self.assertNotIn("elevated_until", sql)

    def test_monotonic_version_guard(self):
        persist_observation(
            self.cursor,
            self.customer,
            self.observation,
        )

        sql = self.cursor.execute.call_args.args[0]

        self.assertIn(
            "EXCLUDED.source_version >",
            sql,
        )

        self.assertIn(
            "EXCLUDED.updated_at >",
            sql,
        )

    def test_customer_lock_acquired_first(self):
        persist_observation(
            self.cursor,
            self.customer,
            self.observation,
        )

        first = self.cursor.execute.call_args_list[0]

        self.assertIn(
            "pg_advisory_xact_lock",
            first.args[0],
        )


if __name__ == "__main__":
    unittest.main()
