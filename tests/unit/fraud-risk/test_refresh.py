"""Profile freshness and refresh deadline tests."""

import asyncio
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock

from application.domain.refresh import assess_with_refresh
from application.domain.screening import Decision, RiskFacts


class ProfileRefreshTests(unittest.IsolatedAsyncioTestCase):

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

        self.stale = replace(
            self.facts,
            profile_updated_at=self.now
            - timedelta(minutes=20),
        )

    async def test_fresh_profile_no_refresh(self):
        refresh = AsyncMock()

        result = await assess_with_refresh(
            self.facts, self.now, refresh
        )

        self.assertTrue(result.may_proceed)
        refresh.assert_not_awaited()

    async def test_stale_profile_refreshed(self):
        refresh = AsyncMock(
            return_value=(self.now, self.facts)
        )

        result = await assess_with_refresh(
            self.stale, self.now, refresh
        )

        self.assertTrue(result.may_proceed)
        refresh.assert_awaited_once_with(2)

    async def test_refreshed_risk_requires_review(self):
        elevated = replace(
            self.facts,
            recent_risk_events=3,
        )

        refresh = AsyncMock(
            return_value=(self.now, elevated)
        )

        result = await assess_with_refresh(
            self.stale, self.now, refresh
        )

        self.assertEqual(result.decision, Decision.REVIEW)

    async def test_refresh_timeout(self):
        async def slow_refresh(timeout):
            await asyncio.sleep(1)
            return self.now, self.facts

        result = await assess_with_refresh(
            self.stale,
            self.now,
            slow_refresh,
            timeout_seconds=0.02,
        )

        self.assertEqual(
            result.reason_code,
            "PROFILE_REFRESH_TIMEOUT",
        )

    async def test_refresh_failure(self):
        refresh = AsyncMock(
            side_effect=ConnectionError("Unavailable")
        )

        result = await assess_with_refresh(
            self.stale, self.now, refresh
        )

        self.assertEqual(
            result.decision,
            Decision.UNAVAILABLE,
        )

    async def test_stale_refresh_rejected(self):
        refresh = AsyncMock(
            return_value=(self.now, self.stale)
        )

        result = await assess_with_refresh(
            self.stale, self.now, refresh
        )

        self.assertFalse(result.may_proceed)

    async def test_aml_rejection_never_refreshes(self):
        facts = replace(self.stale, aml_passed=False)
        refresh = AsyncMock()

        result = await assess_with_refresh(
            facts, self.now, refresh
        )

        self.assertEqual(
            result.reason_code,
            "AML_NOT_PASSED",
        )
        refresh.assert_not_awaited()

    async def test_refresh_cannot_change_aml(self):
        refresh = AsyncMock(
            return_value=(
                self.now,
                replace(self.facts, aml_passed=False),
            )
        )

        result = await assess_with_refresh(
            self.stale, self.now, refresh
        )

        self.assertEqual(
            result.reason_code,
            "PROFILE_REFRESH_INVALID",
        )

    async def test_excessive_deadline_rejected(self):
        with self.assertRaises(ValueError):
            await assess_with_refresh(
                self.stale,
                self.now,
                AsyncMock(),
                timeout_seconds=3,
            )


if __name__ == "__main__":
    unittest.main()
