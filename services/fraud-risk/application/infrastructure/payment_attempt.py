"""Record the current payment inside the screening transaction."""

from uuid import NAMESPACE_URL, uuid5

from application.domain.events import RiskEvent
from application.infrastructure.repository import (
    RiskDataUnavailable,
    lock_customer,
)


def persist_payment_attempt(
    cursor,
    identity,
    amount,
    currency,
    normalized_exposure,
):
    """Persist one payment attempt using trusted payment evidence."""

    lock_customer(cursor, identity.customer_id)

    cursor.execute("SELECT clock_timestamp()")
    now = cursor.fetchone()[0]

    event = RiskEvent(
        event_id=uuid5(
            NAMESPACE_URL,
            f"resilience-sim:payment-attempt:"
            f"{identity.product}:{identity.transaction_id}",
        ),
        customer_id=identity.customer_id,
        transaction_id=identity.transaction_id,
        product=identity.product,
        amount=amount,
        currency=currency,
        event_type="PAYMENT_ATTEMPT",
        occurred_at=now,
        normalized_exposure=normalized_exposure,
    )

    cursor.execute(
        """
        SELECT customer_id, amount, currency,
               normalized_exposure, event_type
        FROM risk_events
        WHERE product = %s
          AND transaction_id = %s
        """,
        (
            identity.product,
            identity.transaction_id,
        ),
    )

    existing_attempt = False

    for row in cursor.fetchall():
        customer, value, code, exposure, event_type = row

        if (
            customer != identity.customer_id
            or value != amount
            or code != currency
            or exposure != normalized_exposure
        ):
            raise RiskDataUnavailable(
                "Payment attempt evidence conflicts"
            )

        if event_type == "PAYMENT_ATTEMPT":
            existing_attempt = True

    if existing_attempt:
        return False

    cursor.execute(
        """
        INSERT INTO risk_events (
            event_id, customer_id, transaction_id,
            product, amount, currency, event_type,
            occurred_at, normalized_exposure
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (event_id) DO NOTHING
        RETURNING event_id
        """,
        (
            event.event_id,
            event.customer_id,
            event.transaction_id,
            event.product,
            event.amount,
            event.currency,
            event.event_type,
            event.occurred_at,
            event.normalized_exposure,
        ),
    )

    if cursor.fetchone() is None:
        raise RiskDataUnavailable(
            "Payment attempt identity conflict"
        )

    return True
