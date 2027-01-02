"""Atomic, idempotent confirmation of immutable FX quotations."""

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from uuid import UUID, uuid4

from application.domain.quotation import (
    PaymentDetails,
    QuoteMismatch,
    validate_confirmation,
)

from application.infrastructure.quote_repository import (
    QuoteConflict,
    database_time,
    restore_quote,
    restore_details,
)


from application.infrastructure.outbox_repository import (
    record_confirmation_event,
)


@dataclass(frozen=True)
class ConfirmationRequest:
    operation_id: UUID
    quote_id: UUID
    transaction_id: UUID
    details: PaymentDetails
    confirmed: bool

    def __post_init__(self):
        for value in (
            self.operation_id,
            self.quote_id,
            self.transaction_id,
        ):
            if not isinstance(value, UUID):
                raise ValueError("UUID required")

        if not isinstance(self.details, PaymentDetails):
            raise ValueError("Payment details required")

        if self.confirmed is not True:
            raise QuoteMismatch(
                "Explicit confirmation required"
            )

    def fingerprint(self):
        payload = {
            "quote_id": str(self.quote_id),
            "transaction_id": str(self.transaction_id),
            "payment_fingerprint": self.details.fingerprint(),
            "confirmed": self.confirmed,
        }

        return hashlib.sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()


@dataclass(frozen=True)
class Confirmation:
    confirmation_id: UUID
    operation_id: UUID
    quote_id: UUID
    transaction_id: UUID
    confirmed_at: datetime


def acquire_locks(cursor, request):
    keys = sorted([
        (
            f"fx-confirm-operation:"
            f"{request.details.product}:"
            f"{request.details.customer_id}:"
            f"{request.operation_id}"
        ),
        f"fx-confirm-quote:{request.quote_id}",
        (
            f"fx-confirm-transaction:"
            f"{request.details.product}:"
            f"{request.transaction_id}"
        ),
    ])

    for key in keys:
        cursor.execute(
            """
            SELECT pg_advisory_xact_lock(
                hashtextextended(%s, 0)
            )
            """,
            (key,),
        )


def find_existing(cursor, request):
    cursor.execute(
        """
        SELECT
            confirmation_id,
            operation_id,
            quote_id,
            transaction_id,
            confirmed_at,
            request_fingerprint
        FROM public.quote_confirmations
        WHERE customer_id = %s
          AND product = %s
          AND operation_id = %s
        """,
        (
            request.details.customer_id,
            request.details.product,
            request.operation_id,
        ),
    )

    return cursor.fetchone()


def restore_confirmation(row, fingerprint):
    if row[5] != fingerprint:
        raise QuoteConflict(
            "Confirmation operation reused with changed request"
        )

    return Confirmation(
        confirmation_id=row[0],
        operation_id=row[1],
        quote_id=row[2],
        transaction_id=row[3],
        confirmed_at=row[4],
    )


def load_quote(cursor, request):
    cursor.execute(
        """
        SELECT
            quote_id, payment_details, rate_id,
            pricing_version, exchange_rate,
            destination_amount, fee, total_debit_amount,
            created_at, expires_at, request_fingerprint
        FROM public.quotes
        WHERE quote_id = %s
          AND customer_id = %s
          AND product = %s
        """,
        (
            request.quote_id,
            request.details.customer_id,
            request.details.product,
        ),
    )

    row = cursor.fetchone()

    if row is None:
        raise QuoteMismatch("Quotation unavailable")

    return restore_quote(row)


def acquire_family_lock(cursor, request):
    """Serialize confirmations belonging to one quotation family."""

    cursor.execute(
        """
        WITH RECURSIVE lineage AS (
            SELECT quote_id, previous_quote_id
            FROM public.quotes
            WHERE quote_id = %s

            UNION

            SELECT parent.quote_id, parent.previous_quote_id
            FROM lineage AS child
            JOIN public.quotes AS parent
              ON parent.quote_id = child.previous_quote_id
        )
        SELECT quote_id
        FROM lineage
        WHERE previous_quote_id IS NULL
        """,
        (request.quote_id,),
    )

    root = cursor.fetchone()

    if root is None:
        raise QuoteConflict("Quotation family root unavailable")

    cursor.execute(
        """
        SELECT pg_advisory_xact_lock(
            hashtextextended(%s, 0)
        )
        """,
        (f"fx-confirm-family:{root[0]}",),
    )


def validate_confirmation_lineage(cursor, request):
    """Validate confirmation history across the replacement chain."""

    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.quote_confirmations
            WHERE quote_id = %s
        )
        """,
        (request.quote_id,),
    )

    if cursor.fetchone()[0]:
        raise QuoteConflict("Quote already confirmed")

    cursor.execute(
        """
        WITH RECURSIVE lineage AS (
            SELECT
                quote_id,
                previous_quote_id,
                ARRAY[quote_id] AS visited,
                0 AS depth
            FROM public.quotes
            WHERE quote_id = %s

            UNION ALL

            SELECT
                parent.quote_id,
                parent.previous_quote_id,
                child.visited || parent.quote_id,
                child.depth + 1
            FROM lineage AS child
            JOIN public.quotes AS parent
              ON parent.quote_id = child.previous_quote_id
            WHERE NOT parent.quote_id = ANY(child.visited)
        ),
        family AS (
            SELECT quote_id
            FROM lineage
            WHERE previous_quote_id IS NULL

            UNION

            SELECT child.quote_id
            FROM public.quotes AS child
            JOIN family AS parent
              ON child.previous_quote_id = parent.quote_id
        )
        SELECT
            confirmation.quote_id,
            confirmation.transaction_id,
            confirmation.customer_id,
            confirmation.product,
            lineage.depth
        FROM family
        JOIN public.quote_confirmations AS confirmation
          ON confirmation.quote_id = family.quote_id
        LEFT JOIN lineage
          ON lineage.quote_id = family.quote_id
        WHERE lineage.depth IS NULL OR lineage.depth > 0
        ORDER BY lineage.depth NULLS LAST
        """,
        (request.quote_id,),
    )

    history = cursor.fetchall()

    if any(row[4] is None for row in history):
        raise QuoteConflict(
            "Competing quotation branch already confirmed"
        )

    ancestors = history

    for ancestor in ancestors:
        if (
            ancestor[1] != request.transaction_id
            or ancestor[2] != request.details.customer_id
            or ancestor[3] != request.details.product
        ):
            raise QuoteConflict(
                "Replacement belongs to an existing transaction"
            )

    cursor.execute(
        """
        SELECT
            previous.quote_id,
            previous.customer_id,
            previous.payment_details,
            previous.expires_at,
            candidate.previous_quote_id,
            candidate.created_at
        FROM public.quote_confirmations AS confirmation
        JOIN public.quotes AS previous
          ON previous.quote_id = confirmation.quote_id
        CROSS JOIN public.quotes AS candidate
        WHERE confirmation.product = %s
          AND confirmation.transaction_id = %s
          AND candidate.quote_id = %s
        ORDER BY
            confirmation.confirmed_at DESC,
            confirmation.confirmation_id DESC
        LIMIT 1
        """,
        (
            request.details.product,
            request.transaction_id,
            request.quote_id,
        ),
    )

    previous = cursor.fetchone()

    if previous is None:
        if ancestors:
            raise QuoteConflict(
                "Inconsistent confirmation history"
            )
        return

    (
        previous_quote_id,
        previous_customer_id,
        previous_payment_details,
        previous_expiry,
        candidate_previous_id,
        candidate_created_at,
    ) = previous

    if previous_customer_id != request.details.customer_id:
        raise QuoteConflict("Transaction ownership mismatch")

    if not ancestors or ancestors[0][0] != previous_quote_id:
        raise QuoteConflict(
            "Replacement must follow latest confirmed quotation"
        )

    if candidate_created_at < previous_expiry:
        raise QuoteConflict(
            "Replacement created before previous quote expired"
        )

    if (
        restore_details(previous_payment_details).fingerprint()
        != request.details.fingerprint()
    ):
        raise QuoteConflict(
            "Replacement payment details changed"
        )


def confirm_quote(connection, request):
    fingerprint = request.fingerprint()

    with connection:
        with connection.cursor() as cursor:
            acquire_locks(cursor, request)

            existing = find_existing(cursor, request)

            if existing is not None:
                return restore_confirmation(
                    existing, fingerprint
                )

            quote = load_quote(cursor, request)

            acquire_family_lock(cursor, request)

            validate_confirmation_lineage(cursor, request)

            now = database_time(cursor)

            validate_confirmation(
                quote,
                request.details,
                now,
                confirmed=request.confirmed,
            )

            confirmation_id = uuid4()

            cursor.execute(
                """
                WITH decision_clock AS MATERIALIZED (
                    SELECT clock_timestamp() AS accepted_at
                )
                INSERT INTO public.quote_confirmations (
                    confirmation_id,
                    operation_id,
                    quote_id,
                    customer_id,
                    product,
                    transaction_id,
                    request_fingerprint,
                    confirmed_at
                )
                SELECT
                    %s, %s, q.quote_id, q.customer_id,
                    q.product, %s, %s, c.accepted_at
                FROM public.quotes AS q
                CROSS JOIN decision_clock AS c
                WHERE q.quote_id = %s
                  AND q.customer_id = %s
                  AND q.product = %s
                  AND c.accepted_at >= q.created_at
                  AND c.accepted_at < q.expires_at
                ON CONFLICT DO NOTHING
                RETURNING confirmed_at
                """,
                (
                    confirmation_id,
                    request.operation_id,
                    request.transaction_id,
                    fingerprint,
                    request.quote_id,
                    request.details.customer_id,
                    request.details.product,
                ),
            )

            inserted = cursor.fetchone()

            if inserted is None:
                existing = find_existing(cursor, request)

                if existing is not None:
                    return restore_confirmation(
                        existing, fingerprint
                    )

                validate_confirmation_lineage(cursor, request)

                validate_confirmation(
                    quote,
                    request.details,
                    database_time(cursor),
                    confirmed=request.confirmed,
                )

                raise QuoteConflict(
                    "Confirmation could not be persisted"
                )

            confirmation = Confirmation(
                confirmation_id=confirmation_id,
                operation_id=request.operation_id,
                quote_id=request.quote_id,
                transaction_id=request.transaction_id,
                confirmed_at=inserted[0],
            )

            record_confirmation_event(
                cursor, confirmation, quote
            )

            return confirmation
