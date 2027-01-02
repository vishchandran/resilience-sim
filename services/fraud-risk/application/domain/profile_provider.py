"""Trusted synthetic customer risk profile provider."""

from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from uuid import UUID


class ProfileUnavailable(Exception):
    """Current customer profile evidence is unavailable."""


@dataclass(frozen=True)
class ProfileObservation:
    customer_id: UUID
    risk_level: str
    observed_at: datetime
    source_version: int

    def __post_init__(self):
        if not isinstance(self.customer_id, UUID):
            raise ValueError("Invalid customer identity")

        if self.risk_level not in {
            "LOW", "MEDIUM", "HIGH"
        }:
            raise ValueError("Invalid observed risk level")

        if (
            not isinstance(self.observed_at, datetime)
            or self.observed_at.utcoffset() is None
        ):
            raise ValueError("Invalid observation timestamp")

        if (
            type(self.source_version) is not int
            or self.source_version < 1
        ):
            raise ValueError("Invalid source version")


class SyntheticProfileProvider:
    """Read-only, explicitly supplied simulation evidence."""

    def __init__(self, observations):
        validated = {}

        for customer_id, observation in observations.items():
            if not isinstance(
                observation, ProfileObservation
            ):
                raise ValueError("Invalid observation")

            if customer_id != observation.customer_id:
                raise ValueError("Customer identity mismatch")

            validated[customer_id] = observation

        self._observations = MappingProxyType(validated)

    async def refresh(self, customer_id, timeout_seconds):
        if not isinstance(customer_id, UUID):
            raise ValueError("Invalid customer identity")

        if not 0 < timeout_seconds <= 2:
            raise ValueError("Invalid refresh deadline")

        observation = self._observations.get(customer_id)

        if observation is None:
            raise ProfileUnavailable(
                "No trusted profile observation"
            )

        return observation
