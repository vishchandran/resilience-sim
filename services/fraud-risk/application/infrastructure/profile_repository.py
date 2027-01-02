"""Persistent cross-product elevated-risk state."""

from application.domain.screening import (
    Decision,
    ELEVATED_RISK_DURATION,
)
from application.infrastructure.repository import lock_customer


ELEVATION_REASONS = frozenset({
    "VELOCITY_THRESHOLD",
    "EXPOSURE_THRESHOLD",
})


def persist_elevation(cursor, customer_id, result):
    """Persist a new threshold breach within the caller transaction.

    Existing elevation alone must not extend its own expiry.
    This operation does not refresh underlying profile evidence.
    """
    if (
        result.decision is not Decision.REVIEW
        or result.reason_code not in ELEVATION_REASONS
    ):
        return False

    lock_customer(cursor, customer_id)

    cursor.execute("SELECT clock_timestamp()")
    now = cursor.fetchone()[0]
    expiry = now + ELEVATED_RISK_DURATION

    cursor.execute(
        """
        UPDATE risk_profiles
        SET elevated_until = GREATEST(
                COALESCE(elevated_until, %s), %s
            ),
            profile_version = profile_version + 1
        WHERE customer_id = %s
          AND (
              elevated_until IS NULL
              OR elevated_until < %s
          )
        RETURNING customer_id
        """,
        (expiry, expiry, customer_id, expiry),
    )

    return cursor.fetchone() is not None
