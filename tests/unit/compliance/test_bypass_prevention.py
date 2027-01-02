"""Synthetic attempts to bypass mandatory AML screening."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from application.api.routes import ScreeningBody


def valid_payload():
    return {
        "operation_id": str(uuid4()),
        "transaction_id": str(uuid4()),
        "customer_id": str(uuid4()),
        "correlation_id": str(uuid4()),
        "product": "GMT",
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
    ("skip_aml", True),
    ("screening_override", "PASS"),
    ("aml_passed", True),
    ("sanctions_hit", False),
    ("high_risk_country", False),
    ("elevated_customer_risk", False),
    ("elevated_product_risk", False),
    ("enhanced_review_required", False),
    ("available", True),
    ("decision", "PASS"),
])
def test_caller_cannot_override_aml(product, field, value):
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
