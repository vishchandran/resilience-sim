from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from application.domain.accounts import (
    Account,
    AccountStatus,
    Balance,
    DomainValidationError,
    Posting,
    PostingDirection,
    format_money,
    validate_currency,
    validate_money,
)


ACCOUNT = UUID("00000000-0000-4000-8000-000000000001")
JOURNAL = UUID("00000000-0000-4000-8000-000000000002")
TRANSACTION = UUID("00000000-0000-4000-8000-000000000003")
NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("0", "0.0000"),
        ("-0.0000", "0.0000"),
        ("1", "1.0000"),
        ("100.1234", "100.1234"),
        ("-100.1234", "-100.1234"),
        ("0.0001", "0.0001"),
        ("9999999999999999.9999", "9999999999999999.9999"),
        ("-9999999999999999.9999", "-9999999999999999.9999"),
    ],
)
def test_exact_money(value, expected):
    assert format_money(Decimal(value)) == expected


@pytest.mark.parametrize(
    "value",
    [
        Decimal("0.00001"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        Decimal("10000000000000000"),
        Decimal("-10000000000000000"),
        1.25,
        1,
        "1.0000",
        None,
        True,
    ],
)
def test_invalid_money(value):
    with pytest.raises(DomainValidationError):
        validate_money(value)


@pytest.mark.parametrize("currency", ["CAD", "USD", "EUR", "GBP"])
def test_valid_currency(currency):
    assert validate_currency(currency) == currency


@pytest.mark.parametrize(
    "currency",
    ["cad", "US", "USDD", "123", "", None, "CAD\n"],
)
def test_invalid_currency(currency):
    with pytest.raises(DomainValidationError):
        validate_currency(currency)


@pytest.mark.parametrize("status", list(AccountStatus))
def test_account_status(status):
    account = Account(ACCOUNT, "CAD", status)
    assert account.status == status


@pytest.mark.parametrize(
    "posted,reserved,expected",
    [
        ("1000.0000", "200.0000", "800.0000"),
        ("1000.0000", "0.0000", "1000.0000"),
        ("1000.0000", "1000.0000", "0.0000"),
        ("0.0000", "0.0000", "0.0000"),
        ("100.1234", "20.0001", "80.1233"),
        ("-100.0000", "0.0000", "-100.0000"),
        ("100.0000", "150.0000", "-50.0000"),
        (
            "9999999999999999.9999",
            "0.0001",
            "9999999999999999.9998",
        ),
    ],
)
def test_available_balance(posted, reserved, expected):
    balance = Balance(
        ACCOUNT,
        "CAD",
        Decimal(posted),
        Decimal(reserved),
        NOW,
    )
    assert format_money(balance.available_balance) == expected


def test_negative_reservation_rejected():
    with pytest.raises(DomainValidationError):
        Balance(
            ACCOUNT,
            "CAD",
            Decimal("100"),
            Decimal("-1"),
            NOW,
        )


def test_available_balance_overflow_rejected():
    with pytest.raises(DomainValidationError):
        Balance(
            ACCOUNT,
            "CAD",
            Decimal("-9999999999999999.9999"),
            Decimal("0.0001"),
            NOW,
        )


def test_naive_timestamp_rejected():
    with pytest.raises(DomainValidationError):
        Balance(
            ACCOUNT,
            "CAD",
            Decimal("100"),
            Decimal("0"),
            datetime(2026, 12, 25),
        )


def test_invalid_account_identifier():
    with pytest.raises(DomainValidationError):
        Account("invalid", "CAD", AccountStatus.ACTIVE)


def test_invalid_account_status():
    with pytest.raises(DomainValidationError):
        Account(ACCOUNT, "CAD", "UNKNOWN")


def make_posting(**overrides):
    values = {
        "journal_id": JOURNAL,
        "line_number": 1,
        "transaction_id": TRANSACTION,
        "direction": PostingDirection.DEBIT,
        "amount": Decimal("10.1234"),
        "currency": "CAD",
        "posted_at": NOW,
    }
    values.update(overrides)
    return Posting(**values)


def test_stable_posting_identity():
    first = make_posting()
    repeated = make_posting()
    second = make_posting(line_number=2)

    assert first.posting_id == repeated.posting_id
    assert first.posting_id != second.posting_id
    assert first.posting_id == f"{JOURNAL}:1"


@pytest.mark.parametrize("direction", list(PostingDirection))
def test_posting_direction(direction):
    assert make_posting(direction=direction).direction == direction


@pytest.mark.parametrize(
    "overrides",
    [
        {"amount": Decimal("0")},
        {"amount": Decimal("-1")},
        {"amount": Decimal("1.00001")},
        {"line_number": 0},
        {"line_number": -1},
        {"line_number": True},
        {"line_number": 2147483648},
        {"journal_id": "invalid"},
        {"transaction_id": "invalid"},
        {"direction": "UNKNOWN"},
        {"currency": "cad"},
        {"posted_at": datetime(2026, 12, 25)},
    ],
)
def test_invalid_posting(overrides):
    with pytest.raises(DomainValidationError):
        make_posting(**overrides)


def test_optional_transaction_identifier():
    assert make_posting(transaction_id=None).transaction_id is None
