"""Idempotent risk event ingestion."""

from application.infrastructure.repository import lock_customer
from application.domain.normalization import normalize_exposure


class EventConflict(Exception):
    """An event identifier was reused with different content."""


def record_event(connection, event):
    """Persist trusted event identity and risk history atomically."""

    expected = normalize_exposure(
        event.amount, event.currency
    )

    if event.normalized_exposure != expected:
        raise EventConflict(
            "Risk event normalization mismatch"
        )

    values = (
        event.event_id,
        event.customer_id,
        event.transaction_id,
        event.product,
        event.amount,
        event.currency,
        event.event_type,
        event.occurred_at,
        event.normalized_exposure,
    )

    with connection:
        with connection.cursor() as cursor:
            lock_customer(cursor, event.customer_id)

            cursor.execute(
                """
                SELECT pg_advisory_xact_lock(
                    hashtextextended(%s, 0)
                )
                """,
                (
                    f"fraud-transaction:{event.product}:"
                    f"{event.transaction_id}",
                ),
            )

            cursor.execute("SELECT clock_timestamp()")
            now = cursor.fetchone()[0]

            if event.occurred_at > now:
                raise ValueError("Future risk event")

            # Register every received event, including logical
            # duplicates, without counting additional exposure.
            cursor.execute(
                """
                INSERT INTO risk_event_receipts (
                    event_id, customer_id, transaction_id,
                    product, amount, currency, event_type,
                    occurred_at, normalized_exposure
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (event_id) DO NOTHING
                RETURNING event_id
                """,
                values,
            )

            if cursor.fetchone() is None:
                cursor.execute(
                    """
                    SELECT event_id, customer_id, transaction_id,
                           product, amount, currency, event_type,
                           occurred_at, normalized_exposure
                    FROM risk_event_receipts
                    WHERE event_id = %s
                    """,
                    (event.event_id,),
                )

                existing = cursor.fetchone()

                if existing is None or tuple(existing) != values:
                    raise EventConflict(
                        "Risk event content conflict"
                    )

                return False

            # Check internally generated event identities too.
            cursor.execute(
                """
                SELECT event_id, customer_id, transaction_id,
                       product, amount, currency, event_type,
                       occurred_at, normalized_exposure
                FROM risk_events
                WHERE event_id = %s
                """,
                (event.event_id,),
            )

            existing = cursor.fetchone()

            if existing is not None:
                if tuple(existing) != values:
                    raise EventConflict(
                        "Risk event content conflict"
                    )

                return False

            cursor.execute(
                """
                SELECT customer_id, amount, currency,
                       normalized_exposure, event_type
                FROM risk_events
                WHERE product = %s
                  AND transaction_id = %s
                """,
                (
                    event.product,
                    event.transaction_id,
                ),
            )

            expected_payment = (
                event.customer_id,
                event.amount,
                event.currency,
                event.normalized_exposure,
            )

            existing_attempt = False

            for row in cursor.fetchall():
                if tuple(row[:4]) != expected_payment:
                    raise EventConflict(
                        "Payment evidence conflict"
                    )

                if row[4] == "PAYMENT_ATTEMPT":
                    existing_attempt = True

            if (
                event.event_type == "PAYMENT_ATTEMPT"
                and existing_attempt
            ):
                return False

            cursor.execute(
                """
                INSERT INTO risk_events (
                    event_id, customer_id, transaction_id,
                    product, amount, currency, event_type,
                    occurred_at, normalized_exposure
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING
                RETURNING event_id
                """,
                values,
            )

            if cursor.fetchone() is None:
                raise EventConflict(
                    "Concurrent risk event identity conflict"
                )

            return True
