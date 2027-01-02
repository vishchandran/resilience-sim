"""Synthetic profile source trust boundary tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
    SyntheticProfileProvider,
)


class ProfileProviderTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.customer = uuid4()
        self.now = datetime.now(timezone.utc)

        self.observation = ProfileObservation(
            customer_id=self.customer,
            risk_level="LOW",
            observed_at=self.now,
            source_version=1,
        )

        self.provider = SyntheticProfileProvider({
            self.customer: self.observation,
        })

    async def test_known_customer(self):
        result = await self.provider.refresh(
            self.customer, 2
        )

        self.assertEqual(result, self.observation)

    async def test_unknown_customer_holds(self):
        with self.assertRaises(ProfileUnavailable):
            await self.provider.refresh(uuid4(), 2)

    async def test_original_timestamp_preserved(self):
        result = await self.provider.refresh(
            self.customer, 2
        )

        self.assertEqual(
            result.observed_at,
            self.now,
        )

    async def test_invalid_deadline(self):
        with self.assertRaises(ValueError):
            await self.provider.refresh(
                self.customer, 3
            )

    async def test_invalid_customer(self):
        with self.assertRaises(ValueError):
            await self.provider.refresh("customer", 2)

    def test_customer_binding(self):
        with self.assertRaises(ValueError):
            SyntheticProfileProvider({
                uuid4(): self.observation,
            })

    def test_invalid_risk_level(self):
        with self.assertRaises(ValueError):
            replace(
                self.observation,
                risk_level="UNKNOWN",
            )

    def test_invalid_timestamp(self):
        with self.assertRaises(ValueError):
            replace(
                self.observation,
                observed_at=self.now.replace(
                    tzinfo=None
                ),
            )

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            replace(
                self.observation,
                source_version=0,
            )

    def test_source_snapshot_isolated(self):
        observations = {
            self.customer: self.observation,
        }

        provider = SyntheticProfileProvider(
            observations
        )

        observations.clear()

        self.assertEqual(
            provider._observations[self.customer],
            self.observation,
        )


if __name__ == "__main__":
    unittest.main()
