"""Bounded transaction-level fraud retries."""

from dataclasses import dataclass
from uuid import UUID

from application.domain.clearance import ScreeningIdentity


MAX_ATTEMPTS = 3


class RetryNotAllowed(Exception):
    """The transaction cannot be screened again automatically."""


@dataclass(frozen=True)
class PreviousAttempt:
    decision_id: UUID
    identity: ScreeningIdentity
    decision: str
    attempt_number: int


def next_attempt(identity, previous):
    if previous is None:
        return 1, None

    if previous.identity != identity:
        raise RetryNotAllowed(
            "Transaction screening identity changed"
        )

    if previous.decision != "UNAVAILABLE":
        raise RetryNotAllowed(
            "Terminal fraud decision cannot be retried"
        )

    if not 1 <= previous.attempt_number < MAX_ATTEMPTS:
        raise RetryNotAllowed(
            "Fraud screening attempt limit reached"
        )

    return (
        previous.attempt_number + 1,
        previous.decision_id,
    )
