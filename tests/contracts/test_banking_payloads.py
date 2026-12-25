"""Positive and negative banking payload contract tests.

Synthetic fixtures only. No runtime financial acceptance is implied.
"""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]

SPEC = json.loads(
    (ROOT / "contracts/banking/v1/openapi.json").read_text()
)

ACCOUNT = "11111111-1111-4111-8111-111111111111"
QUOTE = "22222222-2222-4222-8222-222222222222"
PAYMENT = "33333333-3333-4333-8333-333333333333"
JOURNAL = "44444444-4444-4444-8444-444444444444"

NOW = "2026-12-24T21:00:00Z"
EXPIRY = "2026-12-24T21:05:00Z"

BENEFICIARY = {
    "name": "Synthetic Beneficiary",
    "account_reference": "SYNTHETIC-001",
    "country": "US",
}

GMT_REQUEST = {
    "source_account_id": ACCOUNT,
    "source_amount": "100.0000",
    "target_currency": "USD",
    "beneficiary": BENEFICIARY,
    "payment_purpose": "Synthetic payment",
}

WIRE_REQUEST = {
    **GMT_REQUEST,
    "beneficiary": {
        **BENEFICIARY,
        "bank_identifier": "TESTUS33",
        "address": "Synthetic address",
    },
}

FIXTURES = {
    "Account": {
        "account_id": ACCOUNT,
        "currency": "CAD",
        "status": "ACTIVE",
    },
    "Balance": {
        "account_id": ACCOUNT,
        "currency": "CAD",
        "posted_balance": "1000.0000",
        "reserved_balance": "100.0000",
        "available_balance": "900.0000",
        "as_of": NOW,
    },
    "Posting": {
        "posting_id": JOURNAL,
        "journal_id": JOURNAL,
        "transaction_id": PAYMENT,
        "direction": "DEBIT",
        "amount": "100.0000",
        "currency": "CAD",
        "posted_at": NOW,
    },
    "GMTQuoteRequest": GMT_REQUEST,
    "WireQuoteRequest": WIRE_REQUEST,
    "PaymentQuote": {
        "quote_id": QUOTE,
        "source_account_id": ACCOUNT,
        "source_currency": "CAD",
        "target_currency": "USD",
        "source_amount": "100.0000",
        "target_amount": "75.0000",
        "exchange_rate": "0.75000000",
        "fee_amount": "2.0000",
        "total_debit_amount": "102.0000",
        "created_at": NOW,
        "expires_at": EXPIRY,
    },
    "PaymentConfirmation": {
        "quote_id": QUOTE,
        "confirmed": True,
    },
    "PaymentAcceptance": {
        "payment_id": PAYMENT,
        "status": "PENDING",
        "accepted_at": NOW,
    },
    "PaymentStatusResponse": {
        "payment_id": PAYMENT,
        "quote_id": QUOTE,
        "status": "PENDING",
        "source_account_id": ACCOUNT,
        "source_amount": "100.0000",
        "source_currency": "CAD",
        "target_amount": "75.0000",
        "target_currency": "USD",
        "created_at": NOW,
        "updated_at": NOW,
    },
}

FIXTURES["AccountList"] = {
    "accounts": [FIXTURES["Account"]]
}

FIXTURES["PostingHistory"] = {
    "postings": [FIXTURES["Posting"]],
    "next_cursor": None,
}


def validator(schema):
    return Draft202012Validator(
        {
            "$schema": (
                "https://json-schema.org/draft/2020-12/schema"
            ),
            "components": SPEC["components"],
            "allOf": [schema],
        },
        format_checker=FormatChecker(),
    )


def component(name):
    return validator({
        "$ref": f"#/components/schemas/{name}"
    })


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_complete_valid_payload(name):
    component(name).validate(FIXTURES[name])


REQUIRED_FIELDS = [
    (name, field)
    for name in FIXTURES
    for field in SPEC["components"]["schemas"][name].get(
        "required", []
    )
]


@pytest.mark.parametrize("name,field", REQUIRED_FIELDS)
def test_missing_required_field(name, field):
    payload = copy.deepcopy(FIXTURES[name])
    del payload[field]

    assert not component(name).is_valid(payload)


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_reject_unknown_payload_fields(name):
    payload = copy.deepcopy(FIXTURES[name])
    payload["unexpected_internal_field"] = "synthetic"

    assert not component(name).is_valid(payload)


@pytest.mark.parametrize(
    "name,field,value",
    [
        ("Account", "account_id", "invalid-uuid"),
        ("Account", "status", "UNKNOWN"),
        ("Account", "currency", "cad"),
        ("Balance", "posted_balance", 1000.0),
        ("Balance", "reserved_balance", "-1.0000"),
        ("Balance", "as_of", "invalid-date"),
        ("Posting", "direction", "TRANSFER"),
        ("Posting", "amount", "0.0000"),
        ("Posting", "amount", "-1.0000"),
        ("Posting", "posted_at", "invalid-date"),
        ("GMTQuoteRequest", "source_amount", "0.0000"),
        ("GMTQuoteRequest", "source_amount", "-1.0000"),
        ("GMTQuoteRequest", "source_amount", 100.0),
        ("GMTQuoteRequest", "target_currency", "usd"),
        ("WireQuoteRequest", "source_account_id", "invalid"),
        ("PaymentQuote", "fee_amount", "-1.0000"),
        ("PaymentQuote", "exchange_rate", "0.00000000"),
        ("PaymentQuote", "expires_at", "invalid-date"),
        ("PaymentConfirmation", "confirmed", False),
        ("PaymentConfirmation", "confirmed", "true"),
        ("PaymentConfirmation", "confirmed", 1),
        ("PaymentConfirmation", "quote_id", "invalid"),
        ("PaymentAcceptance", "status", "SUCCESSFUL"),
        ("PaymentAcceptance", "status", "FAILED"),
        ("PaymentStatusResponse", "status", "UNKNOWN"),
        ("PaymentStatusResponse", "updated_at", "invalid-date"),
    ],
)
def test_invalid_payload_field(name, field, value):
    payload = copy.deepcopy(FIXTURES[name])
    payload[field] = value

    assert not component(name).is_valid(payload)


@pytest.mark.parametrize(
    "status",
    ["PENDING", "SUCCESSFUL", "REJECTED", "FAILED"],
)
def test_supported_customer_status(status):
    payload = copy.deepcopy(FIXTURES["PaymentStatusResponse"])
    payload["status"] = status

    component("PaymentStatusResponse").validate(payload)


@pytest.mark.parametrize(
    "name",
    ["GMTQuoteRequest", "WireQuoteRequest"],
)
def test_missing_beneficiary_account(name):
    payload = copy.deepcopy(FIXTURES[name])
    del payload["beneficiary"]["account_reference"]

    assert not component(name).is_valid(payload)


def test_invalid_wire_bank_identifier():
    payload = copy.deepcopy(WIRE_REQUEST)
    payload["beneficiary"]["bank_identifier"] = "invalid"

    assert not component("WireQuoteRequest").is_valid(payload)


def test_missing_wire_bank_identifier():
    payload = copy.deepcopy(WIRE_REQUEST)
    del payload["beneficiary"]["bank_identifier"]

    assert not component("WireQuoteRequest").is_valid(payload)


def test_client_cannot_override_confirmed_quote_amount():
    payload = copy.deepcopy(FIXTURES["PaymentConfirmation"])
    payload["source_amount"] = "1.0000"

    assert not component("PaymentConfirmation").is_valid(payload)


def test_client_cannot_override_customer_identity():
    payload = copy.deepcopy(GMT_REQUEST)
    payload["customer_id"] = ACCOUNT

    assert not component("GMTQuoteRequest").is_valid(payload)


REQUEST_CASES = [
    ("/api/v1/gmt/quotes", "GMTQuoteRequest"),
    ("/api/v1/wire/quotes", "WireQuoteRequest"),
    ("/api/v1/gmt/transfers", "PaymentConfirmation"),
    ("/api/v1/wire/payments", "PaymentConfirmation"),
]


@pytest.mark.parametrize("route,name", REQUEST_CASES)
def test_operation_request_schema(route, name):
    operation = SPEC["paths"][route]["post"]

    assert operation["requestBody"]["required"] is True

    schema = operation["requestBody"]["content"][
        "application/json"
    ]["schema"]

    validator(schema).validate(FIXTURES[name])


RESPONSE_CASES = [
    ("/api/v1/accounts", "get", "200", "AccountList"),
    (
        "/api/v1/accounts/{account_id}/balance",
        "get", "200", "Balance",
    ),
    (
        "/api/v1/accounts/{account_id}/transactions",
        "get", "200", "PostingHistory",
    ),
    ("/api/v1/gmt/quotes", "post", "201", "PaymentQuote"),
    ("/api/v1/wire/quotes", "post", "201", "PaymentQuote"),
    (
        "/api/v1/gmt/transfers",
        "post", "202", "PaymentAcceptance",
    ),
    (
        "/api/v1/wire/payments",
        "post", "202", "PaymentAcceptance",
    ),
    (
        "/api/v1/gmt/transfers/{payment_id}",
        "get", "200", "PaymentStatusResponse",
    ),
    (
        "/api/v1/wire/payments/{payment_id}",
        "get", "200", "PaymentStatusResponse",
    ),
]


@pytest.mark.parametrize(
    "route,method,status,name",
    RESPONSE_CASES,
)
def test_operation_response_schema(route, method, status, name):
    response = SPEC["paths"][route][method]["responses"][status]

    schema = response["content"]["application/json"]["schema"]

    validator(schema).validate(FIXTURES[name])


@pytest.mark.parametrize(
    "route",
    ["/api/v1/gmt/transfers", "/api/v1/wire/payments"],
)
def test_idempotency_header_contract(route):
    operation = SPEC["paths"][route]["post"]

    header = next(
        parameter
        for parameter in operation["parameters"]
        if parameter["name"].lower() == "idempotency-key"
    )

    assert header["in"] == "header"
    assert header["required"] is True

    check = validator(header["schema"])

    assert check.is_valid("synthetic-key-0001")
    assert not check.is_valid("short")
    assert not check.is_valid("invalid key with spaces")
    assert not check.is_valid("x" * 129)

    assert "Location" in operation["responses"]["202"]["headers"]
