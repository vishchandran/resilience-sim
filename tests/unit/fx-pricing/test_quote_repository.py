from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.domain.quotation import (
    PaymentDetails,
    PricingUnavailable,
)

from application.infrastructure.quote_repository import (
    QuoteConflict,
    details_payload,
    persist_quote,
    request_fingerprint,
    restore_details,
    restore_quote,
)


NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def details():
    return PaymentDetails(
        customer_id=uuid4(),
        source_account_id=uuid4(),
        product="GMT",
        source_currency="CAD",
        target_currency="USD",
        source_amount=Decimal("100.0000"),
        beneficiary_name="Synthetic Beneficiary",
        beneficiary_account="SYNTHETIC-001",
        beneficiary_country="US",
        payment_purpose="Synthetic payment",
    )


@pytest.fixture
def db():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    return connection, cursor


def existing_row(details):
    return (
        uuid4(),
        details_payload(details),
        uuid4(),
        "synthetic-pricing-v1",
        Decimal("0.75000000"),
        Decimal("75.0000"),
        Decimal("2.0000"),
        Decimal("102.0000"),
        NOW,
        NOW + timedelta(seconds=60),
        request_fingerprint(details),
    )


def rate_row():
    return (
        uuid4(),
        "CAD",
        "USD",
        Decimal("0.7500000000"),
        NOW - timedelta(minutes=1),
        NOW + timedelta(minutes=5),
    )


def pricing_row():
    return (
        uuid4(),
        "synthetic-pricing-v1",
        {
            "synthetic": True,
            "currency_pairs": {
                "CAD/USD": {
                    "fee_amount": "2.0000",
                    "target_decimal_places": 2,
                }
            },
        },
        NOW - timedelta(minutes=1),
    )


def test_details_roundtrip(details):
    assert restore_details(details_payload(details)) == details


def test_fingerprint_equivalent_amount(details):
    equivalent = replace(
        details, source_amount=Decimal("100")
    )

    assert request_fingerprint(details) == request_fingerprint(
        equivalent
    )


def test_fingerprint_changed_beneficiary(details):
    changed = replace(
        details, beneficiary_account="OTHER-001"
    )

    assert request_fingerprint(details) != request_fingerprint(
        changed
    )


def test_fingerprint_replacement_lineage(details):
    assert request_fingerprint(details) != request_fingerprint(
        details, uuid4()
    )


def test_restore_original_quote(details):
    row = existing_row(details)
    quote = restore_quote(row)

    assert quote.quote_id == row[0]
    assert quote.details == details
    assert quote.total_debit_amount == Decimal("102.0000")


def test_replay_before_current_pricing(db, details):
    connection, cursor = db

    row = existing_row(details)
    cursor.fetchone.return_value = row

    result = persist_quote(
        connection, uuid4(), details
    )

    assert result.quote_id == row[0]
    assert cursor.execute.call_count == 2
    assert cursor.fetchall.call_count == 0


def test_changed_request_conflict(db, details):
    connection, cursor = db

    row = existing_row(details)
    cursor.fetchone.return_value = row

    with pytest.raises(QuoteConflict):
        persist_quote(
            connection,
            uuid4(),
            replace(details, payment_purpose="Changed"),
        )


def test_new_quote(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
        (NOW,),
        (uuid4(),),
    ]

    cursor.fetchall.side_effect = [
        [rate_row()],
        [pricing_row()],
    ]

    quote = persist_quote(
        connection, uuid4(), details
    )

    assert quote.target_amount == Decimal("75.0000")
    assert quote.total_debit_amount == Decimal("102.0000")
    assert quote.created_at == NOW
    assert quote.expires_at == NOW + timedelta(seconds=60)

    assert "INSERT INTO public.quotes" in (
        cursor.execute.call_args.args[0]
    )


def test_missing_rate(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
    ]

    cursor.fetchall.return_value = []

    with pytest.raises(PricingUnavailable):
        persist_quote(connection, uuid4(), details)


def test_missing_pricing(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
    ]

    cursor.fetchall.side_effect = [
        [rate_row()],
        [],
    ]

    with pytest.raises(PricingUnavailable):
        persist_quote(connection, uuid4(), details)


def test_rate_expires_during_lookup(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
        (NOW + timedelta(minutes=5),),
    ]

    cursor.fetchall.side_effect = [
        [rate_row()],
        [pricing_row()],
    ]

    with pytest.raises(PricingUnavailable):
        persist_quote(connection, uuid4(), details)


def test_replacement_of_unexpired_quote(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
        (
            details.customer_id,
            details.product,
            NOW + timedelta(seconds=1),
            details_payload(details),
        ),
    ]

    with pytest.raises(QuoteConflict):
        persist_quote(
            connection,
            uuid4(),
            details,
            previous_quote_id=uuid4(),
        )


def test_replacement_wrong_customer(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
        (
            uuid4(),
            details.product,
            NOW - timedelta(seconds=1),
            details_payload(details),
        ),
    ]

    with pytest.raises(QuoteConflict):
        persist_quote(
            connection,
            uuid4(),
            details,
            previous_quote_id=uuid4(),
        )


def test_replacement_after_expiry(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
        (
            details.customer_id,
            details.product,
            NOW,
            details_payload(details),
        ),
        (NOW,),
        (uuid4(),),
    ]

    cursor.fetchall.side_effect = [
        [rate_row()],
        [pricing_row()],
    ]

    previous = uuid4()

    result = persist_quote(
        connection,
        uuid4(),
        details,
        previous_quote_id=previous,
    )

    assert result.quote_id != previous
    assert result.expires_at == NOW + timedelta(seconds=60)

    assert cursor.execute.call_args.args[1][-1] == previous


def test_ambiguous_rate(db, details):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        (NOW,),
    ]

    cursor.fetchall.return_value = [
        rate_row(),
        rate_row(),
    ]

    with pytest.raises(PricingUnavailable):
        persist_quote(connection, uuid4(), details)
