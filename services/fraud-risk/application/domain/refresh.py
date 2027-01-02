"""Bounded asynchronous risk profile refresh."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime

from application.domain.screening import (
    Decision,
    FraudResult,
    RiskFacts,
    REFRESH_DEADLINE_SECONDS,
    evaluate,
)


async def assess_with_refresh(
    facts: RiskFacts,
    now: datetime,
    refresh: Callable[
        [float], Awaitable[tuple[datetime, RiskFacts]]
    ],
    *,
    timeout_seconds=REFRESH_DEADLINE_SECONDS,
):
    """Refresh stale evidence or hold.

    The refresh adapter must use cancellable asynchronous I/O
    and enforce its own transport deadline.
    """

    if not 0 < timeout_seconds <= REFRESH_DEADLINE_SECONDS:
        raise ValueError("Invalid refresh deadline")

    initial = evaluate(facts, now)

    if not initial.refresh_required:
        return initial

    def hold(reason):
        return FraudResult(
            decision=Decision.UNAVAILABLE,
            reason_code=reason,
            screening_type=initial.screening_type,
            refresh_required=True,
        )

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds

    try:
        async with asyncio.timeout_at(deadline):
            refreshed_now, refreshed_facts = await refresh(
                timeout_seconds
            )

            if loop.time() >= deadline:
                return hold("PROFILE_REFRESH_TIMEOUT")

            if not isinstance(refreshed_facts, RiskFacts):
                return hold("PROFILE_REFRESH_INVALID")

            if (
                refreshed_facts.aml_passed != facts.aml_passed
                or refreshed_now < now
            ):
                return hold("PROFILE_REFRESH_INVALID")

            if (
                facts.profile_updated_at is not None
                and (
                    refreshed_facts.profile_updated_at is None
                    or refreshed_facts.profile_updated_at
                    <= facts.profile_updated_at
                )
            ):
                return hold("PROFILE_REFRESH_NOT_CURRENT")

            result = evaluate(
                refreshed_facts,
                refreshed_now,
            )

            if result.refresh_required:
                return hold("PROFILE_REFRESH_NOT_CURRENT")

            return result

    except TimeoutError:
        return hold("PROFILE_REFRESH_TIMEOUT")
    except Exception:
        return hold("PROFILE_REFRESH_FAILED")
