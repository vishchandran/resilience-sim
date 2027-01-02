"""Trusted internal risk event contract."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


def validate_amount(value):
    if (
        not isinstance(value, Decimal)
        or not value.is_finite()
        or value < 0
        or value >= Decimal("10000000000000000")
        or value.as_tuple().exponent < -4
    ):
        raise ValueError("Invalid risk event amount")


@dataclass(frozen=True)
class RiskEvent:
    event_id: UUID
    customer_id: UUID
    transaction_id: UUID
    product: str
    amount: Decimal
    currency: str
    event_type: str
    occurred_at: datetime
    normalized_exposure: Decimal

    def __post_init__(self):
        for value in (
            self.event_id,
            self.customer_id,
            self.transaction_id,
        ):
            if not isinstance(value, UUID):
                raise ValueError("Invalid event identifier")

        if self.product not in {"GMT", "WIRE"}:
            raise ValueError("Invalid product")

        if (
            not isinstance(self.currency, str)
            or len(self.currency) != 3
            or not self.currency.isascii()
            or not self.currency.isalpha()
            or not self.currency.isupper()
        ):
            raise ValueError("Invalid currency")

        if self.event_type not in {
            "PAYMENT_ATTEMPT",
            "SCREENING_REJECTED",
            "SCREENING_REVIEW",
        }:
            raise ValueError("Unsupported risk event type")

        if (
            not isinstance(self.occurred_at, datetime)
            or self.occurred_at.utcoffset() is None
        ):
            raise ValueError("Timezone-aware timestamp required")

        validate_amount(self.amount)
        validate_amount(self.normalized_exposure)
