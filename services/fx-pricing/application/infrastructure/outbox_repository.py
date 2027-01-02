"""Durable FX confirmation event persistence."""

import json
from uuid import NAMESPACE_URL, uuid5


EVENT_TYPE = "fx.quote.confirmed.v1"


def confirmation_event_id(confirmation_id):
    return uuid5(
        NAMESPACE_URL,
        f"resilience-sim:{EVENT_TYPE}:{confirmation_id}",
    )


def record_confirmation_event(
    cursor, confirmation, quote
):
    if confirmation.quote_id != quote.quote_id:
        raise ValueError("Confirmation and quote mismatch")

    event_id = confirmation_event_id(
        confirmation.confirmation_id
    )

    payload = {
        "event_id": str(event_id),
        "schema_version": 1,
        "confirmation_id": str(
            confirmation.confirmation_id
        ),
        "operation_id": str(
            confirmation.operation_id
        ),
        "quote_id": str(quote.quote_id),
        "transaction_id": str(
            confirmation.transaction_id
        ),
        "customer_id": str(
            quote.details.customer_id
        ),
        "source_account_id": str(
            quote.details.source_account_id
        ),
        "product": quote.details.product,
        "source_currency": quote.details.source_currency,
        "target_currency": quote.details.target_currency,
        "source_amount": format(
            quote.details.source_amount, ".4f"
        ),
        "target_amount": format(
            quote.target_amount, ".4f"
        ),
        "exchange_rate": format(
            quote.exchange_rate, ".8f"
        ),
        "fee_amount": format(
            quote.fee_amount, ".4f"
        ),
        "total_debit_amount": format(
            quote.total_debit_amount, ".4f"
        ),
        "rate_id": str(quote.rate_id),
        "pricing_version": quote.pricing_version,
        "payment_fingerprint": (
            quote.details.fingerprint()
        ),
        "quote_created_at": (
            quote.created_at.isoformat()
        ),
        "quote_expires_at": (
            quote.expires_at.isoformat()
        ),
        "confirmed_at": (
            confirmation.confirmed_at.isoformat()
        ),
    }

    cursor.execute(
        """
        INSERT INTO public.outbox_events (
            event_id,
            aggregate_id,
            event_type,
            payload
        )
        VALUES (%s, %s, %s, %s::jsonb)
        """,
        (
            event_id,
            quote.quote_id,
            EVENT_TYPE,
            json.dumps(payload),
        ),
    )

    return event_id
