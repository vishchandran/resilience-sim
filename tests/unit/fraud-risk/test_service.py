"""Fraud service orchestration regression tests."""

import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
)
from application.service import screen_payment


class FraudServiceTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.customer = uuid4()

        self.request = SimpleNamespace(
            identity=SimpleNamespace(
                customer_id=self.customer,
            )
        )

        self.connect = MagicMock()
        self.provider = AsyncMock()

        self.observation = ProfileObservation(
            customer_id=self.customer,
            risk_level="LOW",
            observed_at=datetime.now(timezone.utc),
            source_version=1,
        )

        self.provider.refresh.return_value = (
            self.observation
        )

        self.result = (uuid4(), "decision")

        refresh_patch = patch(
            "application.service.requires_refresh",
            return_value=True,
        )

        finalize_patch = patch(
            "application.service.finalize",
            return_value=self.result,
        )

        self.refresh = refresh_patch.start()
        self.finalize = finalize_patch.start()

        self.addCleanup(refresh_patch.stop)
        self.addCleanup(finalize_patch.stop)

    async def test_refresh_and_finalize(self):
        result = await screen_payment(
            self.connect,
            self.provider,
            self.request,
        )

        self.assertEqual(result, self.result)

        self.provider.refresh.assert_awaited_once_with(
            self.customer, 2
        )

        self.finalize.assert_called_once_with(
            self.connect,
            self.request,
            self.observation,
        )

    async def test_no_refresh_when_not_required(self):
        self.refresh.return_value = False

        await screen_payment(
            self.connect,
            self.provider,
            self.request,
        )

        self.provider.refresh.assert_not_awaited()

        self.finalize.assert_called_once_with(
            self.connect,
            self.request,
            None,
        )

    async def test_provider_failure_finalizes_without_refresh(self):
        self.provider.refresh.side_effect = (
            ProfileUnavailable("Unavailable")
        )

        await screen_payment(
            self.connect,
            self.provider,
            self.request,
        )

        self.finalize.assert_called_once_with(
            self.connect,
            self.request,
            None,
        )

    async def test_database_failure_propagates(self):
        self.refresh.side_effect = (
            ConnectionError("Database unavailable")
        )

        with self.assertRaises(ConnectionError):
            await screen_payment(
                self.connect,
                self.provider,
                self.request,
            )

        self.provider.refresh.assert_not_awaited()
        self.finalize.assert_not_called()

    async def test_final_decision_failure_propagates(self):
        self.finalize.side_effect = (
            ConnectionError("Database unavailable")
        )

        with self.assertRaises(ConnectionError):
            await screen_payment(
                self.connect,
                self.provider,
                self.request,
            )

    async def test_preflight_finishes_before_provider(self):
        sequence = []

        def inspect(connect, request):
            sequence.append("preflight")
            return True

        async def retrieve(customer_id, timeout):
            sequence.append("provider")
            return self.observation

        def finalize(connect, request, observation):
            sequence.append("finalize")
            return self.result

        self.refresh.side_effect = inspect
        self.provider.refresh.side_effect = retrieve
        self.finalize.side_effect = finalize

        await screen_payment(
            self.connect,
            self.provider,
            self.request,
        )

        self.assertEqual(
            sequence,
            ["preflight", "provider", "finalize"],
        )


if __name__ == "__main__":
    unittest.main()
