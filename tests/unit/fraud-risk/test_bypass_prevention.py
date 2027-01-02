"""Synthetic attempts to bypass mandatory fraud controls."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from application.api.routes import (
    EvidenceBody,
    RiskEventBody,
    ScreeningBody,
)


def valid_payload():
    return {
        "operation_id": str(uuid4()),
        "transaction_id": str(uuid4()),
        "customer_id": str(uuid4()),
        "correlation_id": str(uuid4()),
        "compliance_decision_id": str(uuid4()),
        "product": "GMT",
        "amount": "100.0000",
        "currency": "CAD",
    }


@pytest.mark.parametrize("product", ["GMT", "WIRE"])
def test_valid_operational_request(product):
    payload = valid_payload()
    payload["product"] = product
    assert ScreeningBody.model_validate(payload).product == product


@pytest.mark.parametrize("product", ["GMT", "WIRE"])
@pytest.mark.parametrize("field,value", [
    ("bypass", True),
    ("skip_screening", True),
    ("skip_fraud", True),
    ("skip_aml", True),
    ("screening_override", "PASS"),
    ("aml_passed", True),
    ("risk_level", "LOW"),
    ("recent_risk_events", 0),
    ("cumulative_exposure", "0"),
    ("normalized_exposure", "0"),
    ("elevated_until", None),
    ("enhanced_screening", False),
    ("decision", "PASS"),
])
def test_caller_cannot_override_fraud(product, field, value):
    payload = valid_payload()
    payload["product"] = product
    payload[field] = value

    with pytest.raises(ValidationError) as error:
        ScreeningBody.model_validate(payload)

    assert any(
        item["type"] == "extra_forbidden"
        and item["loc"] == (field,)
        for item in error.value.errors()
    )


@pytest.mark.parametrize("product", ["GMT", "WIRE"])
def test_aml_evidence_identifier_is_mandatory(product):
    payload = valid_payload()
    payload["product"] = product
    del payload["compliance_decision_id"]

    with pytest.raises(ValidationError):
        ScreeningBody.model_validate(payload)


@pytest.mark.parametrize("model", [
    ScreeningBody,
    EvidenceBody,
    RiskEventBody,
])
def test_all_operational_models_forbid_extra_fields(model):
    assert model.model_config["extra"] == "forbid"
