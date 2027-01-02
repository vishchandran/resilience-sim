from dataclasses import replace, FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from application.domain.quotation import (
    PaymentDetails,
    Pricing,
    Rate,
    QuoteExpired,
    QuoteMismatch,
    PricingUnavailable,
    create_quote,
    validate_confirmation,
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
        source_amount=Decimal("1000.0000"),
        beneficiary_name="Synthetic Beneficiary",
        beneficiary_account="SYNTHETIC-001",
        beneficiary_country="US",
        payment_purpose="Synthetic payment",
    )


@pytest.fixture
def rate():
    return Rate(
        rate_id=uuid4(),
        source_currency="CAD",
        target_currency="USD",
        exchange_rate=Decimal("0.75000000"),
        valid_from=NOW - timedelta(minutes=1),
        valid_until=NOW + timedelta(minutes=5),
    )


@pytest.fixture
def pricing():
    return Pricing(
        version="synthetic-pricing-v1",
        product="GMT",
        source_currency="CAD",
        target_currency="USD",
        fee_amount=Decimal("2.0000"),
        target_decimal_places=2,
    )


@pytest.fixture
def quote(details, rate, pricing):
    return create_quote(uuid4(), details, rate, pricing, NOW)


def test_exact_pricing(quote):
    assert quote.target_amount == Decimal("750.0000")
    assert quote.total_debit_amount == Decimal("1002.0000")
    assert quote.response()["exchange_rate"] == "0.75000000"
    assert quote.response()["target_amount"] == "750.0000"


def test_quote_validity(quote):
    assert quote.expires_at - quote.created_at == timedelta(seconds=60)


def test_confirmation_before_expiry(quote, details):
    assert validate_confirmation(
        quote,
        details,
        NOW + timedelta(seconds=59, microseconds=999999),
        confirmed=True,
    ) == quote


@pytest.mark.parametrize("seconds", [60, 61, 120])
def test_expired_quote(quote, details, seconds):
    with pytest.raises(QuoteExpired):
        validate_confirmation(
            quote,
            details,
            NOW + timedelta(seconds=seconds),
            confirmed=True,
        )


@pytest.mark.parametrize("confirmed", [False, None, 1, "true"])
def test_explicit_confirmation(quote, details, confirmed):
    with pytest.raises(QuoteMismatch):
        validate_confirmation(
            quote, details, NOW, confirmed=confirmed
        )


@pytest.mark.parametrize("field,value", [
    ("customer_id", uuid4()),
    ("source_account_id", uuid4()),
    ("beneficiary_name", "Different Beneficiary"),
    ("beneficiary_account", "DIFFERENT-001"),
    ("beneficiary_country", "GB"),
    ("payment_purpose", "Different purpose"),
    ("source_amount", Decimal("1001.0000")),
    ("source_currency", "EUR"),
    ("target_currency", "GBP"),
])
def test_payment_binding(quote, details, field, value):
    changed = replace(details, **{field: value})

    with pytest.raises(QuoteMismatch):
        validate_confirmation(
            quote, changed, NOW, confirmed=True
        )


def test_immutable_quote(quote):
    with pytest.raises(FrozenInstanceError):
        quote.exchange_rate = Decimal("0.80000000")


def test_stale_rate(details, rate, pricing):
    expired = replace(rate, valid_until=NOW)

    with pytest.raises(PricingUnavailable):
        create_quote(uuid4(), details, expired, pricing, NOW)


def test_future_rate(details, rate, pricing):
    future = replace(
        rate, valid_from=NOW + timedelta(seconds=1)
    )

    with pytest.raises(PricingUnavailable):
        create_quote(uuid4(), details, future, pricing, NOW)


def test_rate_pair_mismatch(details, rate, pricing):
    with pytest.raises(PricingUnavailable):
        create_quote(
            uuid4(),
            details,
            replace(rate, target_currency="EUR"),
            pricing,
            NOW,
        )


def test_pricing_product_mismatch(details, rate, pricing):
    with pytest.raises(PricingUnavailable):
        create_quote(
            uuid4(),
            details,
            rate,
            replace(pricing, product="WIRE"),
            NOW,
        )


@pytest.mark.parametrize("amount", [
    100.0,
    Decimal("NaN"),
    Decimal("Infinity"),
    Decimal("-1.0000"),
    Decimal("0.0000"),
    Decimal("1.00001"),
    Decimal("10000000000000000.0000"),
])
def test_invalid_amount(details, amount):
    with pytest.raises(ValueError):
        replace(details, source_amount=amount)


def test_rounding(details, rate, pricing):
    result = create_quote(
        uuid4(),
        replace(details, source_amount=Decimal("1.0000")),
        replace(rate, exchange_rate=Decimal("0.75500000")),
        pricing,
        NOW,
    )

    assert result.target_amount == Decimal("0.7600")


def test_zero_rounded_target(details, rate, pricing):
    with pytest.raises(ValueError):
        create_quote(
            uuid4(),
            replace(details, source_amount=Decimal("0.0001")),
            rate,
            pricing,
            NOW,
        )


def test_total_overflow(details, rate, pricing):
    with pytest.raises(ValueError):
        create_quote(
            uuid4(),
            replace(
                details,
                source_amount=Decimal("9999999999999999.9999"),
            ),
            rate,
            pricing,
            NOW,
        )


def test_wire_details(details, rate, pricing):
    wire = replace(
        details,
        product="WIRE",
        bank_identifier="TESTUS33",
        beneficiary_address="Synthetic address",
    )

    quote = create_quote(
        uuid4(),
        wire,
        rate,
        replace(pricing, product="WIRE"),
        NOW,
    )

    with pytest.raises(QuoteMismatch):
        validate_confirmation(
            quote,
            replace(wire, bank_identifier="TESTUS44"),
            NOW,
            confirmed=True,
        )


def test_wire_requires_bank_details(details):
    with pytest.raises(ValueError):
        replace(details, product="WIRE")


def test_equivalent_decimal_fingerprint(details):
    changed = replace(
        details, source_amount=Decimal("1000")
    )

    assert details.fingerprint() == changed.fingerprint()


def test_confirmation_before_creation(quote, details):
    with pytest.raises(QuoteMismatch):
        validate_confirmation(
            quote,
            details,
            NOW - timedelta(seconds=1),
            confirmed=True,
        )


def test_requote_requires_new_confirmation(
    quote, details, rate, pricing
):
    now = NOW + timedelta(seconds=60)

    with pytest.raises(QuoteExpired):
        validate_confirmation(
            quote, details, now, confirmed=True
        )

    replacement = create_quote(
        uuid4(),
        details,
        replace(rate, exchange_rate=Decimal("0.74000000")),
        pricing,
        now,
    )

    assert replacement.quote_id != quote.quote_id
    assert replacement.target_amount == Decimal("740.0000")
    assert quote.target_amount == Decimal("750.0000")

    with pytest.raises(QuoteMismatch):
        validate_confirmation(
            replacement, details, now, confirmed=False
        )

    assert validate_confirmation(
        replacement, details, now, confirmed=True
    ) == replacement
