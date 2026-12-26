import json
import secrets

from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from jsonschema import Draft202012Validator, FormatChecker

from application.account_service import PostingPage
from application.api.serialization import (
    serialize_account,
    serialize_account_list,
    serialize_balance,
    serialize_history,
    serialize_posting,
    serialize_timestamp,
)
from application.domain.accounts import (
    Account,
    AccountStatus,
    Balance,
    Posting,
    PostingDirection,
)
from application.domain.repository import PostingBoundary
from application.pagination import CursorCodec

CUSTOMER = UUID(int=1)
ACCOUNT = UUID(int=2)
JOURNAL = UUID(int=3)
TRANSACTION = UUID(int=4)

STAMP = datetime(
    2026, 12, 25, 19, 30, 0, 123456,
    tzinfo=timezone.utc,
)

CONTRACT = json.loads(
    Path("contracts/banking/v1/openapi.json").read_text()
)


def validate(name, payload):
    schema = {
        "$schema": (
            "https://json-schema.org/draft/2020-12/schema"
        ),
        "$ref": f"#/components/schemas/{name}",
        "components": CONTRACT["components"],
    }

    Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    ).validate(payload)


@pytest.fixture
def account():
    return Account(
        account_id=ACCOUNT,
        currency="CAD",
        status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def balance():
    return Balance(
        account_id=ACCOUNT,
        currency="CAD",
        posted_balance=Decimal("1250.7500"),
        reserved_balance=Decimal("250.1250"),
        as_of=STAMP,
    )


@pytest.fixture
def posting():
    return Posting(
        journal_id=JOURNAL,
        line_number=1,
        transaction_id=TRANSACTION,
        direction=PostingDirection.DEBIT,
        amount=Decimal("10.1250"),
        currency="CAD",
        posted_at=STAMP,
    )


@pytest.fixture
def codec():
    return CursorCodec(secrets.token_bytes(32))


@pytest.mark.parametrize(
    "status",
    list(AccountStatus),
)
def test_account_statuses(status):
    account = Account(
        account_id=ACCOUNT,
        currency="CAD",
        status=status,
    )

    payload = serialize_account(account)

    validate("Account", payload)

    assert payload == {
        "account_id": str(ACCOUNT),
        "currency": "CAD",
        "status": status.value,
    }


def test_account_list(account):
    payload = serialize_account_list((account,))

    validate("AccountList", payload)

    assert payload == {
        "accounts": [serialize_account(account)],
    }


def test_empty_account_list():
    payload = serialize_account_list(())

    validate("AccountList", payload)

    assert payload == {"accounts": []}


def test_balance_contract(balance):
    payload = serialize_balance(balance)

    validate("Balance", payload)

    assert payload == {
        "account_id": str(ACCOUNT),
        "currency": "CAD",
        "posted_balance": "1250.7500",
        "reserved_balance": "250.1250",
        "available_balance": "1000.6250",
        "as_of": "2026-12-25T19:30:00.123456Z",
    }


def test_zero_balance():
    balance = Balance(
        account_id=ACCOUNT,
        currency="USD",
        posted_balance=Decimal("0"),
        reserved_balance=Decimal("0"),
        as_of=STAMP,
    )

    payload = serialize_balance(balance)

    validate("Balance", payload)

    assert payload["posted_balance"] == "0.0000"
    assert payload["reserved_balance"] == "0.0000"
    assert payload["available_balance"] == "0.0000"


def test_negative_available_balance():
    balance = Balance(
        account_id=ACCOUNT,
        currency="CAD",
        posted_balance=Decimal("10.0000"),
        reserved_balance=Decimal("20.0000"),
        as_of=STAMP,
    )

    payload = serialize_balance(balance)

    validate("Balance", payload)

    assert payload["available_balance"] == "-10.0000"


def test_maximum_precision():
    balance = Balance(
        account_id=ACCOUNT,
        currency="CAD",
        posted_balance=Decimal(
            "9999999999999999.9999"
        ),
        reserved_balance=Decimal("0.0000"),
        as_of=STAMP,
    )

    payload = serialize_balance(balance)

    validate("Balance", payload)

    assert payload["posted_balance"] == (
        "9999999999999999.9999"
    )


def test_posting_contract(posting):
    payload = serialize_posting(posting)

    validate("Posting", payload)

    assert payload == {
        "posting_id": f"{JOURNAL}:1",
        "journal_id": str(JOURNAL),
        "transaction_id": str(TRANSACTION),
        "direction": "DEBIT",
        "amount": "10.1250",
        "currency": "CAD",
        "posted_at": "2026-12-25T19:30:00.123456Z",
    }


@pytest.mark.parametrize(
    "direction",
    list(PostingDirection),
)
def test_posting_directions(direction):
    posting = Posting(
        journal_id=JOURNAL,
        line_number=2,
        transaction_id=TRANSACTION,
        direction=direction,
        amount=Decimal("0.0001"),
        currency="CAD",
        posted_at=STAMP,
    )

    payload = serialize_posting(posting)

    validate("Posting", payload)

    assert payload["direction"] == direction.value
    assert payload["amount"] == "0.0001"


def test_nullable_transaction_identifier():
    posting = Posting(
        journal_id=JOURNAL,
        line_number=1,
        transaction_id=None,
        direction=PostingDirection.CREDIT,
        amount=Decimal("100.0000"),
        currency="CAD",
        posted_at=STAMP,
    )

    payload = serialize_posting(posting)

    validate("Posting", payload)

    assert payload["transaction_id"] is None


def test_history_with_cursor(posting, codec):
    boundary = PostingBoundary.from_posting(
        posting
    )

    page = PostingPage(
        postings=(posting,),
        next_boundary=boundary,
    )

    payload = serialize_history(
        page, CUSTOMER, ACCOUNT, codec
    )

    validate("PostingHistory", payload)

    assert payload["postings"] == [
        serialize_posting(posting)
    ]

    assert codec.decode(
        payload["next_cursor"],
        CUSTOMER,
        ACCOUNT,
    ) == boundary


def test_final_history_page(posting, codec):
    page = PostingPage(
        postings=(posting,),
        next_boundary=None,
    )

    payload = serialize_history(
        page, CUSTOMER, ACCOUNT, codec
    )

    validate("PostingHistory", payload)

    assert payload["next_cursor"] is None


def test_empty_history(codec):
    page = PostingPage(
        postings=(),
        next_boundary=None,
    )

    payload = serialize_history(
        page, CUSTOMER, ACCOUNT, codec
    )

    validate("PostingHistory", payload)

    assert payload == {
        "postings": [],
        "next_cursor": None,
    }


def test_timezone_normalization():
    local = STAMP.astimezone(
        timezone(timedelta(hours=-5))
    )

    assert serialize_timestamp(local) == (
        "2026-12-25T19:30:00.123456Z"
    )


def test_naive_timestamp_rejected():
    with pytest.raises(ValueError):
        serialize_timestamp(
            STAMP.replace(tzinfo=None)
        )


def test_json_serializable_balance(balance):
    payload = serialize_balance(balance)

    assert json.loads(
        json.dumps(payload)
    ) == payload


def test_json_serializable_history(posting, codec):
    page = PostingPage(
        postings=(posting,),
        next_boundary=None,
    )

    payload = serialize_history(
        page, CUSTOMER, ACCOUNT, codec
    )

    assert json.loads(
        json.dumps(payload)
    ) == payload


def test_no_internal_account_fields(account):
    payload = serialize_account(account)

    assert set(payload) == {
        "account_id",
        "currency",
        "status",
    }


def test_no_internal_balance_fields(balance):
    payload = serialize_balance(balance)

    assert set(payload) == {
        "account_id",
        "currency",
        "posted_balance",
        "reserved_balance",
        "available_balance",
        "as_of",
    }
