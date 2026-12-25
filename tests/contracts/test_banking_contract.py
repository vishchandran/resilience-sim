"""Banking API contract tests.

These tests validate specification behaviour and declarations.
They do not establish runtime banking or security effectiveness.
"""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "contracts" / "banking" / "v1"

SPEC = json.loads(
    (CONTRACT / "openapi.json").read_text()
)

CATALOGUE = json.loads(
    (CONTRACT / "error-catalogue.json").read_text()
)["errors"]

CONTROLS = json.loads(
    (CONTRACT / "security-lifecycle-controls.json").read_text()
)["controls"]

SCHEMAS = SPEC["components"]["schemas"]

OPERATIONS = [
    (route, method, operation)
    for route, methods in SPEC["paths"].items()
    for method, operation in methods.items()
    if method in {"get", "post", "put", "patch", "delete"}
]

ERROR_RESPONSES = [
    (route, method, status, response)
    for route, method, operation in OPERATIONS
    for status, response in operation["responses"].items()
    if int(status) >= 400
]

ERROR_CASES = [
    (route, method, status, response, code)
    for route, method, status, response in ERROR_RESPONSES
    for code in response["x-error-codes"]
]


def validator(schema):
    document = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "components": SPEC["components"],
        "allOf": [schema],
    }

    return Draft202012Validator(
        document,
        format_checker=FormatChecker(),
    )


def component(name):
    return validator({
        "$ref": f"#/components/schemas/{name}"
    })


def problem(code):
    entry = CATALOGUE[code]

    return {
        "type": entry["type"],
        "title": "Synthetic contract test",
        "status": entry["status"],
        "detail": "Synthetic test detail",
        "code": code,
        "correlation_id": "contract-test-001",
        "retryable": entry["retryable"],
    }


def test_openapi_standard():
    validate(SPEC)


def test_contract_inventory():
    assert len(OPERATIONS) == 9
    assert len(SCHEMAS) == 20
    assert len(CATALOGUE) == 16
    assert len(CONTROLS) == 22


def test_operation_ids_unique():
    identifiers = [
        operation["operationId"]
        for _, _, operation in OPERATIONS
    ]

    assert len(identifiers) == len(set(identifiers))


@pytest.mark.parametrize(
    "name",
    sorted(SCHEMAS),
)
def test_component_schema_validity(name):
    Draft202012Validator.check_schema(SCHEMAS[name])


@pytest.mark.parametrize(
    "route,method,operation",
    OPERATIONS,
)
def test_customer_authentication_declared(
    route, method, operation
):
    security = operation.get(
        "security",
        SPEC.get("security", [])
    )

    assert security
    assert all(
        "customerBearer" in requirement
        for requirement in security
    )

    scheme = SPEC["components"]["securitySchemes"][
        "customerBearer"
    ]

    assert scheme["type"] == "http"
    assert scheme["scheme"].lower() == "bearer"


@pytest.mark.parametrize(
    "value",
    [
        "0.0000",
        "1.0000",
        "-1.0000",
        "1234567890123456.9999",
        "0.0001",
    ],
)
def test_valid_money(value):
    assert component("Money").is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        10,
        10.25,
        None,
        "",
        "1",
        "1.00",
        "1.00000",
        "01.0000",
        "1e4",
        "NaN",
        "Infinity",
        "12345678901234567.0000",
        " 1.0000",
    ],
)
def test_invalid_money(value):
    assert not component("Money").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["0.0001", "1.0000", "9999999999999999.9999"],
)
def test_positive_money(value):
    assert component("PositiveMoney").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["0.0000", "-0.0001", "-1.0000", 1],
)
def test_reject_nonpositive_money(value):
    assert not component("PositiveMoney").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["0.0000", "0.0001", "1.0000"],
)
def test_nonnegative_money(value):
    assert component("NonNegativeMoney").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["-1.0000", "-0.0001", None],
)
def test_reject_negative_money(value):
    assert not component("NonNegativeMoney").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["CAD", "USD", "EUR"],
)
def test_currency_format(value):
    assert component("Currency").is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["cad", "CA", "USDD", "123", None],
)
def test_invalid_currency_format(value):
    assert not component("Currency").is_valid(value)


@pytest.mark.parametrize(
    "route,method,status,response,code",
    ERROR_CASES,
)
def test_valid_problem_response(
    route, method, status, response, code
):
    schema = response["content"][
        "application/problem+json"
    ]["schema"]

    assert validator(schema).is_valid(problem(code))


@pytest.mark.parametrize(
    "route,method,status,response,code",
    ERROR_CASES,
)
def test_invalid_problem_status(
    route, method, status, response, code
):
    schema = response["content"][
        "application/problem+json"
    ]["schema"]

    payload = problem(code)
    payload["status"] = 200

    assert not validator(schema).is_valid(payload)


@pytest.mark.parametrize(
    "route,method,status,response,code",
    ERROR_CASES,
)
def test_invalid_problem_retryability(
    route, method, status, response, code
):
    schema = response["content"][
        "application/problem+json"
    ]["schema"]

    payload = problem(code)
    payload["retryable"] = not payload["retryable"]

    assert not validator(schema).is_valid(payload)


@pytest.mark.parametrize(
    "route,method,status,response,code",
    ERROR_CASES,
)
def test_invalid_problem_type(
    route, method, status, response, code
):
    schema = response["content"][
        "application/problem+json"
    ]["schema"]

    payload = problem(code)
    payload["type"] = "urn:invalid:contract-test"

    assert not validator(schema).is_valid(payload)


@pytest.mark.parametrize(
    "field",
    [
        "type", "title", "status", "detail",
        "code", "correlation_id", "retryable",
    ],
)
def test_missing_problem_field(field):
    payload = problem("VALIDATION_FAILED")
    del payload[field]

    assert not component("Problem").is_valid(payload)


def test_problem_rejects_internal_details():
    payload = problem("INTERNAL_ERROR")
    payload["stack_trace"] = "synthetic internal trace"

    assert not component("Problem").is_valid(payload)


def test_invalid_correlation_identifier():
    payload = problem("VALIDATION_FAILED")
    payload["correlation_id"] = "invalid identifier"

    assert not component("Problem").is_valid(payload)


@pytest.mark.parametrize(
    "route,method,operation",
    OPERATIONS,
)
def test_response_security_headers(
    route, method, operation
):
    for status, response in operation["responses"].items():
        headers = response["headers"]

        assert headers["Cache-Control"]["schema"][
            "const"
        ] == "no-store"

        assert "X-Correlation-ID" in headers

        if status == "401":
            assert "WWW-Authenticate" in headers


@pytest.mark.parametrize(
    "route,method,operation",
    OPERATIONS,
)
def test_control_references(
    route, method, operation
):
    known = {control["id"] for control in CONTROLS}

    references = set(operation["x-control-ids"])

    assert references <= known

    assert {
        "BC-SEC-001",
        "BC-SEC-002",
        "BC-SEC-007",
        "BC-SEC-008",
    } <= references


def test_control_inventory_consistency():
    identifiers = {
        control["id"] for control in CONTROLS
    }

    assert len(identifiers) == 22

    assert identifiers == set(
        SPEC["x-security-lifecycle-controls"]["control_ids"]
    )

    assert all(
        control["runtime_validation_status"] == "NOT_EXECUTED"
        for control in CONTROLS
    )


def test_account_operations_exclude_payment_errors():
    prohibited = {
        "INSUFFICIENT_FUNDS",
        "QUOTE_EXPIRED",
        "IDEMPOTENCY_CONFLICT",
        "OUTCOME_UNCERTAIN",
        "INVALID_TRANSACTION_STATE",
    }

    for route, method, operation in OPERATIONS:
        if route.startswith("/api/v1/accounts"):
            for response in operation["responses"].values():
                assert not (
                    set(response.get("x-error-codes", []))
                    & prohibited
                )


def test_empty_account_collection():
    assert component("AccountList").is_valid({
        "accounts": []
    })


def test_posting_identity_required():
    assert "posting_id" in SCHEMAS["Posting"]["required"]


def test_posting_amount_is_positive():
    assert SCHEMAS["Posting"]["properties"]["amount"] == {
        "$ref": "#/components/schemas/PositiveMoney"
    }


def test_reserved_balance_is_nonnegative():
    assert SCHEMAS["Balance"]["properties"][
        "reserved_balance"
    ] == {
        "$ref": "#/components/schemas/NonNegativeMoney"
    }


def test_pagination_contract():
    operation = SPEC["paths"][
        "/api/v1/accounts/{account_id}/transactions"
    ]["get"]

    policy = operation["x-pagination-policy"]

    assert policy["strategy"] == "Keyset pagination"

    assert policy["order"] == [
        "posted_at DESC",
        "stable_posting_identity DESC",
    ]

    assert {
        "verified_customer",
        "account",
    } <= set(policy["cursor_scope"])


@pytest.mark.parametrize(
    "route",
    [
        "/api/v1/gmt/transfers",
        "/api/v1/wire/payments",
    ],
)
def test_payment_acceptance_contract(route):
    operation = SPEC["paths"][route]["post"]

    assert "202" in operation["responses"]

    policy = operation["x-idempotency-policy"]

    assert policy["single_use_quote"] is True
    assert policy["lookup_before_quote_expiry"] is True

    assert policy["identical_replay"] == (
        "Original acceptance receipt"
    )

    assert policy["conflicting_replay"] == (
        "HTTP 409 IDEMPOTENCY_CONFLICT"
    )

    assert set(policy["scope"]) == {
        "verified_customer",
        "product_operation",
        "idempotency_key",
    }


def test_uncertain_outcome_not_automatic_retry():
    assert CATALOGUE["OUTCOME_UNCERTAIN"]["status"] == 503

    assert CATALOGUE["OUTCOME_UNCERTAIN"][
        "retryable"
    ] is False


def test_existing_ciam_contract_declared():
    authentication = SPEC["x-existing-authentication"]
    serialized = json.dumps(authentication)

    assert "resilience-sim-ciam" in serialized
    assert "banking-api" in serialized
    assert "RS256" in serialized
    assert "login" in serialized
    assert "refresh" in serialized
    assert "logout" in serialized


def test_runtime_acceptance_not_claimed():
    review = SPEC["x-contract-review"]

    assert review["runtime_security_acceptance"] == "PENDING"

    assert review[
        "integrated_financial_acceptance"
    ] == "PENDING"
