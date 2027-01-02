"""Immutable FX quotation domain using exact decimal arithmetic."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP, localcontext
import hashlib
import json
import re
from uuid import UUID


QUOTE_VALIDITY_SECONDS = 60
MONEY_PRECISION = Decimal("0.0001")
RATE_PRECISION = Decimal("0.00000001")
MONEY_LIMIT = Decimal("10000000000000000")
RATE_LIMIT = Decimal("1000000000000")


class QuoteExpired(Exception):
    """A new quote and explicit reconfirmation are required."""


class QuoteMismatch(Exception):
    """Quote does not match the authenticated payment context."""


class PricingUnavailable(Exception):
    """Valid rate or pricing configuration is unavailable."""


def validate_decimal(value, precision, limit, *, positive=False):
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError("Exact finite Decimal required")

    if value < 0 or value >= limit:
        raise ValueError("Decimal outside permitted range")

    if positive and value <= 0:
        raise ValueError("Positive value required")

    if value.as_tuple().exponent < precision.as_tuple().exponent:
        raise ValueError("Excess decimal precision")

    return value


def validate_currency(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Z]{3}", value
    ):
        raise ValueError("Invalid currency")


def validate_time(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")


def validate_text(value, maximum):
    if not isinstance(value, str) or not 1 <= len(value) <= maximum:
        raise ValueError("Invalid text field")

    if not value.strip() or "\x00" in value:
        raise ValueError("Invalid text field")


@dataclass(frozen=True)
class PaymentDetails:
    customer_id: UUID
    source_account_id: UUID
    product: str
    source_currency: str
    target_currency: str
    source_amount: Decimal
    beneficiary_name: str
    beneficiary_account: str
    beneficiary_country: str
    payment_purpose: str
    bank_identifier: str | None = None
    beneficiary_address: str | None = None

    def __post_init__(self):
        for value in (self.customer_id, self.source_account_id):
            if not isinstance(value, UUID):
                raise ValueError("UUID required")

        if self.product not in {"GMT", "WIRE"}:
            raise ValueError("Unsupported product")

        validate_currency(self.source_currency)
        validate_currency(self.target_currency)

        validate_decimal(
            self.source_amount,
            MONEY_PRECISION,
            MONEY_LIMIT,
            positive=True,
        )

        validate_text(self.beneficiary_name, 140)
        validate_text(self.beneficiary_account, 64)
        validate_text(self.payment_purpose, 140)

        if not isinstance(self.beneficiary_country, str) or not re.fullmatch(
            r"[A-Z]{2}", self.beneficiary_country
        ):
            raise ValueError("Invalid beneficiary country")

        if self.product == "WIRE":
            if not isinstance(self.bank_identifier, str) or not re.fullmatch(
                r"[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?",
                self.bank_identifier,
            ):
                raise ValueError("Invalid bank identifier")

            validate_text(self.beneficiary_address, 256)

        elif (
            self.bank_identifier is not None
            or self.beneficiary_address is not None
        ):
            raise ValueError("Unexpected Wire beneficiary fields")

    def fingerprint(self):
        payload = {
            **vars(self),
            "customer_id": str(self.customer_id),
            "source_account_id": str(self.source_account_id),
            "source_amount": format(self.source_amount, ".4f"),
        }

        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")

        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class Rate:
    rate_id: UUID
    source_currency: str
    target_currency: str
    exchange_rate: Decimal
    valid_from: datetime
    valid_until: datetime

    def __post_init__(self):
        if not isinstance(self.rate_id, UUID):
            raise ValueError("Rate UUID required")

        validate_currency(self.source_currency)
        validate_currency(self.target_currency)

        validate_decimal(
            self.exchange_rate,
            RATE_PRECISION,
            RATE_LIMIT,
            positive=True,
        )

        validate_time(self.valid_from)
        validate_time(self.valid_until)

        if self.valid_until <= self.valid_from:
            raise ValueError("Invalid rate validity interval")


@dataclass(frozen=True)
class Pricing:
    version: str
    product: str
    source_currency: str
    target_currency: str
    fee_amount: Decimal
    target_decimal_places: int

    def __post_init__(self):
        validate_text(self.version, 128)

        if self.product not in {"GMT", "WIRE"}:
            raise ValueError("Unsupported pricing product")

        validate_currency(self.source_currency)
        validate_currency(self.target_currency)

        validate_decimal(
            self.fee_amount,
            MONEY_PRECISION,
            MONEY_LIMIT,
        )

        if (
            type(self.target_decimal_places) is not int
            or not 0 <= self.target_decimal_places <= 4
        ):
            raise ValueError("Invalid currency rounding precision")


@dataclass(frozen=True)
class Quote:
    quote_id: UUID
    details: PaymentDetails
    rate_id: UUID
    pricing_version: str
    exchange_rate: Decimal
    target_amount: Decimal
    fee_amount: Decimal
    total_debit_amount: Decimal
    created_at: datetime
    expires_at: datetime

    def response(self):
        return {
            "quote_id": str(self.quote_id),
            "source_account_id": str(self.details.source_account_id),
            "source_currency": self.details.source_currency,
            "target_currency": self.details.target_currency,
            "source_amount": format(
                self.details.source_amount, ".4f"
            ),
            "target_amount": format(self.target_amount, ".4f"),
            "exchange_rate": format(self.exchange_rate, ".8f"),
            "fee_amount": format(self.fee_amount, ".4f"),
            "total_debit_amount": format(
                self.total_debit_amount, ".4f"
            ),
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
        }


def create_quote(quote_id, details, rate, pricing, now):
    if not isinstance(quote_id, UUID):
        raise ValueError("Quote UUID required")

    validate_time(now)

    if not rate.valid_from <= now < rate.valid_until:
        raise PricingUnavailable("Rate unavailable or stale")

    if (
        rate.source_currency != details.source_currency
        or rate.target_currency != details.target_currency
        or pricing.product != details.product
        or pricing.source_currency != details.source_currency
        or pricing.target_currency != details.target_currency
    ):
        raise PricingUnavailable("Rate or pricing mismatch")

    quantum = Decimal(1).scaleb(
        -pricing.target_decimal_places
    )

    with localcontext() as context:
        context.prec = 64

        target = (
            details.source_amount * rate.exchange_rate
        ).quantize(
            quantum,
            rounding=ROUND_HALF_UP,
        ).quantize(MONEY_PRECISION)

        total = (
            details.source_amount + pricing.fee_amount
        ).quantize(MONEY_PRECISION)

    validate_decimal(
        target,
        MONEY_PRECISION,
        MONEY_LIMIT,
        positive=True,
    )

    validate_decimal(
        total,
        MONEY_PRECISION,
        MONEY_LIMIT,
        positive=True,
    )

    return Quote(
        quote_id=quote_id,
        details=details,
        rate_id=rate.rate_id,
        pricing_version=pricing.version,
        exchange_rate=rate.exchange_rate,
        target_amount=target,
        fee_amount=pricing.fee_amount,
        total_debit_amount=total,
        created_at=now,
        expires_at=now + timedelta(
            seconds=QUOTE_VALIDITY_SECONDS
        ),
    )


def validate_confirmation(quote, details, now, *, confirmed):
    validate_time(now)

    if confirmed is not True:
        raise QuoteMismatch("Explicit confirmation required")

    if quote.details.fingerprint() != details.fingerprint():
        raise QuoteMismatch("Payment details do not match quote")

    if now < quote.created_at:
        raise QuoteMismatch("Confirmation precedes quote creation")

    if now >= quote.expires_at:
        raise QuoteExpired("Requote and reconfirm")

    return quote
