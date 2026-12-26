"""Read-only customer account domain models."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, localcontext
from enum import Enum
from uuid import UUID
import re


MONEY_QUANTUM = Decimal("0.0001")
MAX_MONEY = Decimal("9999999999999999.9999")


class DomainValidationError(ValueError):
    """Invalid financial or account domain value."""


class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"
    CLOSED = "CLOSED"


class PostingDirection(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


def validate_currency(currency: str) -> str:
    if not isinstance(currency, str) or not re.fullmatch(
        r"[A-Z]{3}", currency
    ):
        raise DomainValidationError("Invalid currency")
    return currency


def validate_money(value: Decimal) -> Decimal:
    if not isinstance(value, Decimal):
        raise DomainValidationError("Decimal value required")

    if not value.is_finite():
        raise DomainValidationError("Non-finite monetary value")

    if abs(value) > MAX_MONEY:
        raise DomainValidationError("Monetary value out of range")

    with localcontext() as context:
        context.prec = 40
        normalized = value.quantize(MONEY_QUANTUM)

    if normalized != value:
        raise DomainValidationError("Excess monetary precision")

    if normalized == 0:
        return Decimal("0.0000")

    return normalized


def format_money(value: Decimal) -> str:
    return format(validate_money(value), ".4f")


def validate_timestamp(value: datetime) -> None:
    if (
        not isinstance(value, datetime)
        or value.tzinfo is None
        or value.utcoffset() is None
    ):
        raise DomainValidationError(
            "Timezone-aware timestamp required"
        )


@dataclass(frozen=True)
class Account:
    account_id: UUID
    currency: str
    status: AccountStatus

    def __post_init__(self):
        if not isinstance(self.account_id, UUID):
            raise DomainValidationError("Invalid account identifier")

        validate_currency(self.currency)

        if not isinstance(self.status, AccountStatus):
            raise DomainValidationError("Invalid account status")


@dataclass(frozen=True)
class Balance:
    account_id: UUID
    currency: str
    posted_balance: Decimal
    reserved_balance: Decimal
    as_of: datetime

    def __post_init__(self):
        if not isinstance(self.account_id, UUID):
            raise DomainValidationError("Invalid account identifier")

        validate_currency(self.currency)
        validate_money(self.posted_balance)
        validate_money(self.reserved_balance)
        validate_timestamp(self.as_of)

        if self.reserved_balance < 0:
            raise DomainValidationError("Negative reserved balance")

        validate_money(self.available_balance)

    @property
    def available_balance(self) -> Decimal:
        with localcontext() as context:
            context.prec = 40
            return validate_money(
                self.posted_balance - self.reserved_balance
            )


@dataclass(frozen=True)
class Posting:
    journal_id: UUID
    line_number: int
    transaction_id: UUID | None
    direction: PostingDirection
    amount: Decimal
    currency: str
    posted_at: datetime

    def __post_init__(self):
        if not isinstance(self.journal_id, UUID):
            raise DomainValidationError("Invalid journal identifier")

        if (
            type(self.line_number) is not int
            or not 1 <= self.line_number <= 2147483647
        ):
            raise DomainValidationError("Invalid journal line")

        if (
            self.transaction_id is not None
            and not isinstance(self.transaction_id, UUID)
        ):
            raise DomainValidationError(
                "Invalid transaction identifier"
            )

        if not isinstance(self.direction, PostingDirection):
            raise DomainValidationError("Invalid posting direction")

        if validate_money(self.amount) <= 0:
            raise DomainValidationError(
                "Posting amount must be positive"
            )

        validate_currency(self.currency)
        validate_timestamp(self.posted_at)

    @property
    def posting_id(self) -> str:
        return f"{self.journal_id}:{self.line_number}"
