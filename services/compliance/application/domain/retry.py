"""Bounded screening retry policy."""

from dataclasses import dataclass
from typing import Optional

from application.domain.screening import Decision

MAX_ATTEMPTS = 3


class RetryNotAllowed(Exception):
    """Screening cannot proceed through another attempt."""


@dataclass(frozen=True)
class PreviousAttempt:
    decision_id: str
    customer_id: str
    correlation_id: str
    decision: Decision
    attempt_number: int


def next_attempt(request, previous: Optional[PreviousAttempt]):
    if previous is None:
        return 1, None

    if str(request.customer_id) != previous.customer_id:
        raise RetryNotAllowed("Customer identity mismatch")

    if str(request.correlation_id) != previous.correlation_id:
        raise RetryNotAllowed("Correlation identity mismatch")

    if previous.decision != Decision.UNAVAILABLE:
        raise RetryNotAllowed("Previous decision is terminal")

    if not 1 <= previous.attempt_number < MAX_ATTEMPTS:
        raise RetryNotAllowed("Screening retry limit reached")

    return previous.attempt_number + 1, previous.decision_id
