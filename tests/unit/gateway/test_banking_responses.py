import copy
import json

from pathlib import Path
from uuid import UUID

import pytest

from jsonschema import Draft202012Validator, FormatChecker

from application.api.banking_responses import (
    InvalidUpstreamResponse,
    validate_success,
)

from application.infrastructure.ledger_transport import (
    LedgerResponse,
)

from test_banking_forwarding import (
    app,
    authentication,
    transport,
    request,
    assert_problem,
    BASE,
    AUTH,
    CORRELATION,
)


ACCOUNT = UUID(int=101)
JOURNAL = UUID(int=201)
TIME = "2026-12-25T00:00:00.000000Z"

CONTRACT = json.loads(
    Path("contracts/banking/v1/openapi.json").read_text()
)


def contract_validate(schema, payload):
    Draft202012Validator(
        {
            "$ref": f"#/components/schemas/{schema}",
            "components": CONTRACT["components"],
        },
        format_checker=FormatChecker(),
    ).validate(payload)


@pytest.fixture
def account():
    return {
        "account_id": str(ACCOUNT),
        "currency": "CAD",
        "status": "ACTIVE",
    }


@pytest.fixture
def balance():
    return {
        "account_id": str(ACCOUNT),
        "currency": "CAD",
        "posted_balance": "1250.7500",
        "reserved_balance": "250.1250",
        "available_balance": "1000.6250",
        "as_of": TIME,
    }


@pytest.fixture
def posting():
    return {
        "posting_id": f"{JOURNAL}:1",
        "journal_id": str(JOURNAL),
        "transaction_id": str(UUID(int=301)),
        "direction": "DEBIT",
        "amount": "10.1250",
        "currency": "CAD",
        "posted_at": TIME,
    }


def test_valid_accounts(account):
    payload = {"accounts": [account]}

    contract_validate("AccountList", payload)
    validate_success("accounts", payload)


def test_empty_accounts():
    validate_success("accounts", {"accounts": []})


def test_duplicate_accounts(account):
    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "accounts",
            {"accounts": [account, account]},
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("account_id", "invalid"),
        ("currency", "cad"),
        ("currency", "CADX"),
        ("status", "UNKNOWN"),
        ("customer_id", "unexpected"),
        ("internal_detail", "unexpected"),
    ],
)
def test_invalid_account(account, field, value):
    account[field] = value

    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "accounts", {"accounts": [account]}
        )


def test_valid_balance(balance):
    contract_validate("Balance", balance)
    validate_success("balance", balance, ACCOUNT)


@pytest.mark.parametrize(
    "field,value",
    [
        ("account_id", str(UUID(int=999))),
        ("posted_balance", 1250.75),
        ("posted_balance", "1250.75"),
        ("posted_balance", "NaN"),
        ("posted_balance", "Infinity"),
        ("posted_balance", "1e3"),
        ("reserved_balance", "-1.0000"),
        ("available_balance", "1000.6251"),
        ("as_of", "not-a-timestamp"),
        ("as_of", "2026-12-25T00:00:00"),
        ("currency", "invalid"),
        ("database_password", "synthetic"),
    ],
)
def test_invalid_balance(balance, field, value):
    balance[field] = value

    with pytest.raises(InvalidUpstreamResponse):
        validate_success("balance", balance, ACCOUNT)


def test_negative_available_balance(balance):
    balance["posted_balance"] = "10.0000"
    balance["reserved_balance"] = "20.0000"
    balance["available_balance"] = "-10.0000"

    contract_validate("Balance", balance)
    validate_success("balance", balance, ACCOUNT)


def test_maximum_precision(balance):
    balance["posted_balance"] = "9999999999999999.9999"
    balance["reserved_balance"] = "0.0001"
    balance["available_balance"] = "9999999999999999.9998"

    contract_validate("Balance", balance)
    validate_success("balance", balance, ACCOUNT)


def test_valid_history(posting):
    payload = {
        "postings": [posting],
        "next_cursor": None,
    }

    contract_validate("PostingHistory", payload)
    validate_success("transactions", payload, ACCOUNT)


def test_nullable_transaction(posting):
    posting["transaction_id"] = None

    payload = {
        "postings": [posting],
        "next_cursor": None,
    }

    contract_validate("PostingHistory", payload)
    validate_success("transactions", payload, ACCOUNT)


def test_empty_history():
    validate_success(
        "transactions",
        {"postings": [], "next_cursor": None},
        ACCOUNT,
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("posting_id", "invalid"),
        ("posting_id", f"{JOURNAL}:0"),
        ("posting_id", f"{JOURNAL}:2147483648"),
        ("journal_id", str(UUID(int=999))),
        ("transaction_id", "invalid"),
        ("direction", "UNKNOWN"),
        ("amount", "0.0000"),
        ("amount", "-1.0000"),
        ("amount", 10.125),
        ("currency", "cad"),
        ("posted_at", "invalid"),
        ("internal_detail", "unexpected"),
    ],
)
def test_invalid_posting(posting, field, value):
    posting[field] = value

    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {"postings": [posting], "next_cursor": None},
            ACCOUNT,
        )


def test_duplicate_posting(posting):
    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {
                "postings": [posting, posting],
                "next_cursor": None,
            },
            ACCOUNT,
        )


def test_history_order(posting):
    later = copy.deepcopy(posting)
    later["posting_id"] = f"{JOURNAL}:2"

    validate_success(
        "transactions",
        {
            "postings": [later, posting],
            "next_cursor": None,
        },
        ACCOUNT,
    )

    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {
                "postings": [posting, later],
                "next_cursor": None,
            },
            ACCOUNT,
        )


def test_valid_pagination(posting):
    validate_success(
        "transactions",
        {
            "postings": [posting],
            "next_cursor": "abc.def",
        },
        ACCOUNT,
        (("limit", "1"),),
    )


@pytest.mark.parametrize(
    "cursor",
    ["", "invalid", "a" * 513, 123],
)
def test_invalid_cursor(posting, cursor):
    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {
                "postings": [posting],
                "next_cursor": cursor,
            },
            ACCOUNT,
            (("limit", "1"),),
        )


def test_cursor_on_empty_page():
    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {"postings": [], "next_cursor": "abc.def"},
            ACCOUNT,
        )


def test_page_exceeds_requested_limit(posting):
    later = copy.deepcopy(posting)
    later["posting_id"] = f"{JOURNAL}:2"

    with pytest.raises(InvalidUpstreamResponse):
        validate_success(
            "transactions",
            {
                "postings": [later, posting],
                "next_cursor": None,
            },
            ACCOUNT,
            (("limit", "1"),),
        )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"accounts": None},
        {"accounts": "invalid"},
        {"accounts": [None]},
        {"accounts": [], "secret": "synthetic"},
    ],
)
def test_invalid_upstream_success(
    app, transport, payload
):
    transport.get.return_value = LedgerResponse(
        200, payload
    )

    assert_problem(
        request(app, BASE, [AUTH, CORRELATION]),
        503,
        "SERVICE_UNAVAILABLE",
    )


def test_correlation_alignment(app, transport):
    status, headers, _ = request(
        app,
        BASE,
        [AUTH, ("x-correlation-id", "invalid:colon")],
    )

    assert status == 200

    generated = headers["x-correlation-id"]

    assert str(UUID(generated)) == generated
    assert transport.get.call_args.args[2] == generated
