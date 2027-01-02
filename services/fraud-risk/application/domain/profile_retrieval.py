"""Bounded retrieval of trusted customer profile evidence."""

import asyncio

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
)
from application.domain.screening import (
    REFRESH_DEADLINE_SECONDS,
)


async def retrieve_observation(
    provider,
    customer_id,
    *,
    timeout_seconds=REFRESH_DEADLINE_SECONDS,
):
    if not 0 < timeout_seconds <= REFRESH_DEADLINE_SECONDS:
        raise ValueError("Invalid refresh deadline")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds

    try:
        async with asyncio.timeout_at(deadline):
            observation = await provider.refresh(
                customer_id,
                timeout_seconds,
            )

            if loop.time() >= deadline:
                raise ProfileUnavailable(
                    "Profile refresh timed out"
                )

            if (
                not isinstance(
                    observation, ProfileObservation
                )
                or observation.customer_id != customer_id
            ):
                raise ProfileUnavailable(
                    "Invalid profile observation"
                )

            return observation

    except TimeoutError as exc:
        raise ProfileUnavailable(
            "Profile refresh timed out"
        ) from exc

    except ProfileUnavailable:
        raise

    except Exception as exc:
        raise ProfileUnavailable(
            "Profile refresh failed"
        ) from exc
