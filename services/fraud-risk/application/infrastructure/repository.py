"""Service-owned cross-product risk persistence."""

from decimal import Decimal

from application.domain.screening import (
    RiskFacts,
    VELOCITY_WINDOW,
    EXPOSURE_WINDOW,
)


class RiskDataUnavailable(Exception):
    """Required risk evidence is incomplete."""


def lock_customer(cursor, customer_id):
    """Serialize risk operations for the same customer."""
    cursor.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        (f"fraud-risk:{customer_id}",),
    )


def load_risk_facts(
    cursor,
    customer_id,
    *,
    aml_passed,
    enhanced_screening=False,
):
    """Read a consolidated risk snapshot inside a transaction.

    AML status must originate from verified internal evidence.
    This function is not an authentication boundary.
    """
    lock_customer(cursor, customer_id)

    cursor.execute("SELECT clock_timestamp()")
    now = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT risk_level, updated_at, elevated_until
        FROM risk_profiles
        WHERE customer_id = %s
        """,
        (customer_id,),
    )
    profile = cursor.fetchone()

    if profile is None:
        return now, RiskFacts(
            aml_passed=aml_passed,
            profile_updated_at=None,
            risk_level="UNKNOWN",
            recent_risk_events=0,
            cumulative_exposure=Decimal("0"),
            enhanced_screening=enhanced_screening,
        )

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM risk_events
        WHERE customer_id = %s
          AND occurred_at >= %s
          AND occurred_at <= %s
        """,
        (customer_id, now - VELOCITY_WINDOW, now),
    )
    recent_events = cursor.fetchone()[0]

    cursor.execute(
        """
        WITH transaction_exposure AS (
            SELECT
                product,
                transaction_id,
                MAX(normalized_exposure) AS exposure,
                COUNT(*) FILTER (
                    WHERE normalized_exposure IS NULL
                ) AS missing,
                COUNT(DISTINCT normalized_exposure) AS variants
            FROM risk_events
            WHERE customer_id = %s
              AND occurred_at >= %s
              AND occurred_at <= %s
            GROUP BY product, transaction_id
        )
        SELECT
            COALESCE(SUM(exposure), 0),
            COUNT(*) FILTER (
                WHERE missing > 0 OR variants <> 1
            )
        FROM transaction_exposure
        """,
        (customer_id, now - EXPOSURE_WINDOW, now),
    )
    exposure, missing = cursor.fetchone()

    if missing:
        raise RiskDataUnavailable(
            "Required normalized exposure is missing or inconsistent"
        )

    risk_level, updated_at, elevated_until = profile

    return now, RiskFacts(
        aml_passed=aml_passed,
        profile_updated_at=updated_at,
        risk_level=risk_level,
        recent_risk_events=recent_events,
        cumulative_exposure=exposure,
        elevated_until=elevated_until,
        enhanced_screening=enhanced_screening,
    )
