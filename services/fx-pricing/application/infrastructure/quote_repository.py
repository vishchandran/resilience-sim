"""Transactional persistence of immutable FX quotations."""

from decimal import Decimal
import hashlib
import json
from uuid import UUID, uuid4

from application.domain.quotation import (
    PaymentDetails,
    Pricing,
    PricingUnavailable,
    Quote,
    Rate,
    create_quote,
)


class QuoteConflict(Exception):
    """Operation or replacement quotation conflicts."""


def details_payload(details):
    return {
        **vars(details),
        "customer_id": str(details.customer_id),
        "source_account_id": str(details.source_account_id),
        "source_amount": format(details.source_amount, ".4f"),
    }


def restore_details(payload):
    return PaymentDetails(
        **{
            **payload,
            "customer_id": UUID(payload["customer_id"]),
            "source_account_id": UUID(
                payload["source_account_id"]
            ),
            "source_amount": Decimal(payload["source_amount"]),
        }
    )


def request_fingerprint(details, previous_quote_id=None):
    payload = {
        "payment_details": details_payload(details),
        "previous_quote_id": (
            str(previous_quote_id)
            if previous_quote_id is not None
            else None
        ),
    }

    return hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")
    ).hexdigest()


QUOTE_COLUMNS = """
    quote_id,
    payment_details,
    rate_id,
    pricing_version,
    exchange_rate,
    destination_amount,
    fee,
    total_debit_amount,
    created_at,
    expires_at,
    request_fingerprint
"""


def restore_quote(row):
    if row is None or row[1] is None or row[10] is None:
        raise QuoteConflict("Legacy or unavailable quotation")

    return Quote(
        quote_id=row[0],
        details=restore_details(row[1]),
        rate_id=row[2],
        pricing_version=row[3],
        exchange_rate=row[4],
        target_amount=row[5],
        fee_amount=row[6],
        total_debit_amount=row[7],
        created_at=row[8],
        expires_at=row[9],
    )


def lock_operation(cursor, details, operation_id):
    key = (
        f"fx-quote:{details.product}:"
        f"{details.customer_id}:{operation_id}"
    )

    cursor.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        (key,),
    )


def database_time(cursor):
    cursor.execute("SELECT clock_timestamp()")
    return cursor.fetchone()[0]


def load_existing(cursor, details, operation_id):
    cursor.execute(
        """
        SELECT
            quote_id, payment_details, rate_id,
            pricing_version, exchange_rate,
            destination_amount, fee, total_debit_amount,
            created_at, expires_at, request_fingerprint
        FROM public.quotes
        WHERE customer_id = %s
          AND product = %s
          AND operation_id = %s
        """,
        (
            details.customer_id,
            details.product,
            operation_id,
        ),
    )

    return cursor.fetchone()


def validate_replacement(cursor, details, previous_quote_id, now):
    if previous_quote_id is None:
        return

    cursor.execute(
        """
        SELECT
            customer_id, product, expires_at,
            payment_details
        FROM public.quotes
        WHERE quote_id = %s
        """,
        (previous_quote_id,),
    )

    row = cursor.fetchone()

    if row is None or row[3] is None:
        raise QuoteConflict("Previous quotation unavailable")

    if row[0] != details.customer_id or row[1] != details.product:
        raise QuoteConflict("Previous quotation ownership mismatch")

    if row[2] > now:
        raise QuoteConflict("Previous quotation has not expired")

    previous = restore_details(row[3])

    if previous.fingerprint() != details.fingerprint():
        raise QuoteConflict(
            "Changed payment requires a separate quotation"
        )


def load_rate(cursor, details, now):
    cursor.execute(
        """
        SELECT
            rate_id, source_currency,
            destination_currency, exchange_rate,
            effective_at, expires_at
        FROM public.exchange_rates
        WHERE source_currency = %s
          AND destination_currency = %s
          AND effective_at <= %s
          AND expires_at > %s
        ORDER BY effective_at DESC, rate_id
        LIMIT 2
        """,
        (
            details.source_currency,
            details.target_currency,
            now,
            now,
        ),
    )

    rows = cursor.fetchall()

    if not rows:
        raise PricingUnavailable("No valid exchange rate")

    row = rows[0]

    if len(rows) > 1 and rows[1][4] == row[4]:
        raise PricingUnavailable("Ambiguous exchange rate")

    raw_rate = row[3]

    if not raw_rate.is_finite():
        raise PricingUnavailable("Invalid exchange rate")

    rate = raw_rate.quantize(Decimal("0.00000001"))

    if rate != raw_rate:
        raise PricingUnavailable(
            "Rate exceeds supported contract precision"
        )

    try:
        return Rate(
            rate_id=row[0],
            source_currency=row[1],
            target_currency=row[2],
            exchange_rate=rate,
            valid_from=row[4],
            valid_until=row[5],
        )
    except ValueError as exc:
        raise PricingUnavailable("Invalid rate configuration") from exc


def load_pricing(cursor, details, now):
    cursor.execute(
        """
        SELECT
            pricing_rule_id,
            pricing_version,
            rule_definition,
            effective_at
        FROM public.pricing_rules
        WHERE product = %s
          AND effective_at <= %s
        ORDER BY effective_at DESC, pricing_rule_id
        LIMIT 2
        """,
        (details.product, now),
    )

    rows = cursor.fetchall()

    if not rows:
        raise PricingUnavailable("No effective pricing policy")

    row = rows[0]

    if len(rows) > 1 and rows[1][3] == row[3]:
        raise PricingUnavailable("Ambiguous pricing policy")

    try:
        definition = row[2]

        if definition["synthetic"] is not True:
            raise ValueError("Synthetic pricing required")

        pairs = definition["currency_pairs"]

        pair = pairs[
            f"{details.source_currency}/{details.target_currency}"
        ]

        fee = pair["fee_amount"]

        if not isinstance(fee, str):
            raise ValueError("Exact fee string required")

        pricing = Pricing(
            version=row[1],
            product=details.product,
            source_currency=details.source_currency,
            target_currency=details.target_currency,
            fee_amount=Decimal(fee),
            target_decimal_places=pair["target_decimal_places"],
        )

        return row[0], pricing

    except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
        raise PricingUnavailable(
            "Invalid or unsupported pricing configuration"
        ) from exc


def persist_quote(
    connection,
    operation_id,
    details,
    *,
    previous_quote_id=None,
):
    if not isinstance(operation_id, UUID):
        raise ValueError("Operation UUID required")

    if previous_quote_id is not None and not isinstance(
        previous_quote_id, UUID
    ):
        raise ValueError("Previous quote UUID required")

    fingerprint = request_fingerprint(
        details, previous_quote_id
    )

    with connection:
        with connection.cursor() as cursor:
            lock_operation(cursor, details, operation_id)

            existing = load_existing(
                cursor, details, operation_id
            )

            if existing is not None:
                if existing[10] != fingerprint:
                    raise QuoteConflict(
                        "Operation reused with changed request"
                    )

                return restore_quote(existing)

            now = database_time(cursor)

            validate_replacement(
                cursor, details, previous_quote_id, now
            )

            rate = load_rate(cursor, details, now)

            pricing_rule_id, pricing = load_pricing(
                cursor, details, now
            )

            now = database_time(cursor)

            quote = create_quote(
                uuid4(), details, rate, pricing, now
            )

            cursor.execute(
                """
                INSERT INTO public.quotes (
                    quote_id,
                    customer_id,
                    product,
                    rate_id,
                    pricing_rule_id,
                    principal,
                    fee,
                    destination_amount,
                    created_at,
                    expires_at,
                    operation_id,
                    source_account_id,
                    source_currency,
                    target_currency,
                    exchange_rate,
                    pricing_version,
                    total_debit_amount,
                    payment_details,
                    request_fingerprint,
                    previous_quote_id
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s::jsonb, %s, %s
                )
                ON CONFLICT DO NOTHING
                RETURNING quote_id
                """,
                (
                    quote.quote_id,
                    details.customer_id,
                    details.product,
                    quote.rate_id,
                    pricing_rule_id,
                    details.source_amount,
                    quote.fee_amount,
                    quote.target_amount,
                    quote.created_at,
                    quote.expires_at,
                    operation_id,
                    details.source_account_id,
                    details.source_currency,
                    details.target_currency,
                    quote.exchange_rate,
                    quote.pricing_version,
                    quote.total_debit_amount,
                    json.dumps(details_payload(details)),
                    fingerprint,
                    previous_quote_id,
                ),
            )

            inserted = cursor.fetchone()

            if inserted is None:
                existing = load_existing(
                    cursor, details, operation_id
                )

                if existing is None or existing[10] != fingerprint:
                    raise QuoteConflict("Quote identity conflict")

                return restore_quote(existing)

            return quote
