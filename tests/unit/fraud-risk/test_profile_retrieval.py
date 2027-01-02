"""Bounded profile retrieval tests."""

import asyncio
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
)
from application.domain.profile_retrieval import (
    retrieve_observation,
)


class ProfileRetrievalTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.customer = uuid4()

        self.observation = ProfileObservation(
            customer_id=self.customer,
            risk_level="LOW",
            observed_at=datetime.now(timezone.utc),
            source_version=1,
        )

        self.provider = AsyncMock()
        self.provider.refresh.return_value = (
            self.observation
        )

    async def test_valid_observation(self):
        result = await retrieve_observation(
            self.provider,
            self.customer,
        )

        self.assertEqual(
            result, self.observation
        )

    async def test_other_customer_rejected(self):
        with self.assertRaises(ProfileUnavailable):
            await retrieve_observation(
                self.provider,
                uuid4(),
            )

    async def test_invalid_observation_rejected(self):
        self.provider.refresh.return_value = True

        with self.assertRaises(ProfileUnavailable):
            await retrieve_observation(
                self.provider,
                self.customer,
            )

    async def test_provider_failure(self):
        self.provider.refresh.side_effect = (
            ConnectionError("Unavailable")
        )

        with self.assertRaises(ProfileUnavailable):
            await retrieve_observation(
                self.provider,
                self.customer,
            )

    async def test_provider_timeout(self):
        async def slow_refresh(customer_id, timeout):
            await asyncio.sleep(1)
            return self.observation

        self.provider.refresh.side_effect = slow_refresh

        with self.assertRaises(ProfileUnavailable):
            await retrieve_observation(
                self.provider,
                self.customer,
                timeout_seconds=0.02,
            )

    async def test_excessive_deadline_rejected(self):
        with self.assertRaises(ValueError):
            await retrieve_observation(
                self.provider,
                self.customer,
                timeout_seconds=3,
            )


if __name__ == "__main__":
    unittest.main()
