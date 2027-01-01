"""Deterministic synthetic AML screening. Not regulatory policy."""

from dataclasses import dataclass
from enum import Enum
from uuid import UUID


POLICY_VERSION = "synthetic-aml-v1"


class Decision(str, Enum):
    PASS = "PASS"
    REJECT = "REJECT"
    REVIEW = "REVIEW"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class ScreeningRequest:
    operation_id: UUID
    transaction_id: UUID
    customer_id: UUID
    correlation_id: UUID
    product: str

    def __post_init__(self):
        if self.product not in ("GMT", "WIRE"):
            raise ValueError("Unsupported product")
        for value in (
            self.operation_id,
            self.transaction_id,
            self.customer_id,
            self.correlation_id,
        ):
            if not isinstance(value, UUID):
                raise ValueError("Invalid identifier")


@dataclass(frozen=True)
class ScreeningFacts:
    sanctions_hit: bool
    high_risk_country: bool
    elevated_customer_risk: bool
    elevated_product_risk: bool
    enhanced_review_required: bool
    available: bool

    def __post_init__(self):
        for value in vars(self).values():
            if type(value) is not bool:
                raise ValueError("Invalid screening fact")


@dataclass(frozen=True)
class ScreeningResult:
    decision: Decision
    reason_code: str
    enhanced_screening: bool
    policy_version: str = POLICY_VERSION

    @property
    def may_proceed_to_fraud(self):
        return self.decision is Decision.PASS


def evaluate(facts: ScreeningFacts) -> ScreeningResult:
    enhanced = (
        facts.elevated_customer_risk
        or facts.elevated_product_risk
        or facts.enhanced_review_required
    )

    if not facts.available:
        return ScreeningResult(
            Decision.UNAVAILABLE,
            "SCREENING_UNAVAILABLE",
            False,
        )

    if facts.sanctions_hit:
        return ScreeningResult(
            Decision.REJECT,
            "SYNTHETIC_SANCTIONS_MATCH",
            False,
        )

    if facts.high_risk_country:
        return ScreeningResult(
            Decision.REVIEW,
            "SYNTHETIC_COUNTRY_REVIEW",
            False,
        )

    if enhanced and facts.enhanced_review_required:
        return ScreeningResult(
            Decision.REVIEW,
            "ENHANCED_REVIEW_REQUIRED",
            True,
        )

    return ScreeningResult(
        Decision.PASS,
        "ENHANCED_PASS" if enhanced else "BASELINE_PASS",
        enhanced,
    )
