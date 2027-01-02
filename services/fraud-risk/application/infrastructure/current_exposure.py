"""Include the proposed payment without duplicate exposure."""

from dataclasses import replace
from decimal import Decimal

from application.domain.events import validate_amount
from application.domain.screening import EXPOSURE_WINDOW
from application.infrastructure.repository import (
    RiskDataUnavailable,
    lock_customer,
)


def include_current_payment(
    cursor,
    identity,
    facts,
    now,
    normalized_exposure,
):
    """Caller must supply independently verified normalization."""

    validate_amount(normalized_exposure)

    lock_customer(cursor, identity.customer_id)

    cursor.execute(
        """
        SELECT customer_id, normalized_exposure
        FROM risk_events
        WHERE product = %s
          AND transaction_id = %s
        """,
        (
            identity.product,
            identity.transaction_id,
        ),
    )

    for customer_id, exposure in cursor.fetchall():
        if (
            customer_id != identity.customer_id
            or exposure is None
            or exposure != normalized_exposure
        ):
            raise RiskDataUnavailable(
                "Current payment evidence conflicts"
            )

    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM risk_events
            WHERE customer_id = %s
              AND product = %s
              AND transaction_id = %s
              AND occurred_at >= %s
              AND occurred_at <= %s
        )
        """,
        (
            identity.customer_id,
            identity.product,
            identity.transaction_id,
            now - EXPOSURE_WINDOW,
            now,
        ),
    )

    already_counted = cursor.fetchone()[0]

    additional_exposure = (
        Decimal("0")
        if already_counted
        else normalized_exposure
    )

    return replace(
        facts,
        cumulative_exposure=(
            facts.cumulative_exposure
            + additional_exposure
        ),
    )
