"""Transaction-bound Compliance clearance."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ScreeningIdentity:
    transaction_id: UUID
    customer_id: UUID
    correlation_id: UUID
    product: str

    def __post_init__(self):
        for value in (
            self.transaction_id,
            self.customer_id,
            self.correlation_id,
        ):
            if not isinstance(value, UUID):
                raise ValueError("Invalid screening identity")

        if self.product not in {"GMT", "WIRE"}:
            raise ValueError("Invalid product")


@dataclass(frozen=True)
class ComplianceEvidence:
    decision_id: UUID
    operation_id: UUID
    identity: ScreeningIdentity
    decision: str
    policy_version: str
    enhanced_screening: bool

    def __post_init__(self):
        if not isinstance(self.decision_id, UUID):
            raise ValueError("Invalid decision identity")

        if not isinstance(self.operation_id, UUID):
            raise ValueError("Invalid operation identity")

        if not isinstance(self.identity, ScreeningIdentity):
            raise ValueError("Invalid screening identity")

        if self.decision not in {
            "PASS", "REJECT", "REVIEW", "UNAVAILABLE"
        }:
            raise ValueError("Invalid Compliance decision")

        if (
            not isinstance(self.policy_version, str)
            or not self.policy_version.strip()
        ):
            raise ValueError("Missing Compliance policy")

        if type(self.enhanced_screening) is not bool:
            raise ValueError(
                "Invalid enhanced screening indicator"
            )


def has_clearance(identity, evidence):
    """Only matching successful Compliance evidence permits fraud."""

    return (
        isinstance(evidence, ComplianceEvidence)
        and evidence.identity == identity
        and evidence.decision == "PASS"
    )
