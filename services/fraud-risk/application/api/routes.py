"""Authenticated fraud screening and evidence ingestion."""

import asyncio
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StrictBool

from application.domain.clearance import (
    ComplianceEvidence,
    ScreeningIdentity,
)
from application.domain.events import RiskEvent
from application.domain.normalization import (
    NormalizationUnavailable,
    normalize_exposure,
)
from application.domain.retry import RetryNotAllowed
from application.infrastructure.clearance_repository import (
    EvidenceConflict,
    record_compliance_evidence,
)
from application.infrastructure.decision_repository import (
    FraudRequest,
    DecisionConflict,
)
from application.infrastructure.event_repository import (
    EventConflict,
    record_event,
)
from application.service import screen_payment


class InternalBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IdentityBody(InternalBody):
    transaction_id: UUID
    customer_id: UUID
    correlation_id: UUID
    product: Literal["GMT", "WIRE"]

    def identity(self):
        return ScreeningIdentity(
            transaction_id=self.transaction_id,
            customer_id=self.customer_id,
            correlation_id=self.correlation_id,
            product=self.product,
        )


class ScreeningBody(IdentityBody):
    operation_id: UUID
    compliance_decision_id: UUID
    amount: str
    currency: str


class EvidenceBody(IdentityBody):
    decision_id: UUID
    operation_id: UUID
    decision: Literal[
        "PASS", "REJECT", "REVIEW", "UNAVAILABLE"
    ]
    policy_version: str
    enhanced_screening: StrictBool


class RiskEventBody(InternalBody):
    event_id: UUID
    customer_id: UUID
    transaction_id: UUID
    product: Literal["GMT", "WIRE"]
    amount: str
    currency: str
    event_type: Literal[
        "PAYMENT_ATTEMPT",
        "SCREENING_REJECTED",
        "SCREENING_REVIEW",
    ]
    occurred_at: datetime


def exact_amount(value):
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid amount") from exc

    return amount


def persist(connect, writer, value):
    with connect() as connection:
        return writer(connection, value)


def create_router(authenticate, provider, connect):
    router = APIRouter()

    @router.post("/internal/fraud/screen")
    async def screen(
        body: ScreeningBody,
        principal=Depends(authenticate),
    ):
        if principal.role != body.product:
            raise HTTPException(status_code=403)

        try:
            amount = exact_amount(body.amount)

            request = FraudRequest(
                operation_id=body.operation_id,
                identity=body.identity(),
                compliance_decision_id=(
                    body.compliance_decision_id
                ),
                amount=amount,
                currency=body.currency,
                normalized_exposure=normalize_exposure(
                    amount, body.currency
                ),
            )

            decision_id, result = await screen_payment(
                connect, provider, request
            )

        except (DecisionConflict, RetryNotAllowed):
            raise HTTPException(status_code=409) from None

        except (ValueError, NormalizationUnavailable):
            raise HTTPException(status_code=422) from None

        return {
            "decision_id": str(decision_id),
            "operation_id": str(body.operation_id),
            "transaction_id": str(body.transaction_id),
            "correlation_id": str(body.correlation_id),
            "product": body.product,
            "decision": result.decision.value,
            "reason_code": result.reason_code,
            "screening_type": result.screening_type,
            "policy_version": result.policy_version,
            "may_proceed": result.may_proceed,
        }

    @router.post("/internal/fraud/compliance-evidence")
    async def ingest_evidence(
        body: EvidenceBody,
        principal=Depends(authenticate),
    ):
        if principal.role != "COMPLIANCE":
            raise HTTPException(status_code=403)

        try:
            evidence = ComplianceEvidence(
                decision_id=body.decision_id,
                operation_id=body.operation_id,
                identity=body.identity(),
                decision=body.decision,
                policy_version=body.policy_version,
                enhanced_screening=body.enhanced_screening,
            )

            inserted = await asyncio.to_thread(
                persist,
                connect,
                record_compliance_evidence,
                evidence,
            )

        except EvidenceConflict:
            raise HTTPException(status_code=409) from None

        except ValueError:
            raise HTTPException(status_code=422) from None

        return {"inserted": inserted}

    @router.post("/internal/fraud/risk-events")
    async def ingest_event(
        body: RiskEventBody,
        principal=Depends(authenticate),
    ):
        if principal.role != body.product:
            raise HTTPException(status_code=403)

        try:
            amount = exact_amount(body.amount)

            event = RiskEvent(
                event_id=body.event_id,
                customer_id=body.customer_id,
                transaction_id=body.transaction_id,
                product=body.product,
                amount=amount,
                currency=body.currency,
                event_type=body.event_type,
                occurred_at=body.occurred_at,
                normalized_exposure=normalize_exposure(
                    amount, body.currency
                ),
            )

            inserted = await asyncio.to_thread(
                persist, connect, record_event, event
            )

        except EventConflict:
            raise HTTPException(status_code=409) from None

        except (ValueError, NormalizationUnavailable):
            raise HTTPException(status_code=422) from None

        return {"inserted": inserted}

    return router
