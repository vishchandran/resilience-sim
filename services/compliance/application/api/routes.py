"""Internal Compliance API.

Authentication is supplied by the secure runtime.
No customer-facing or unauthenticated screening route.
"""

from uuid import UUID
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from application.domain.screening import ScreeningRequest
from application.domain.retry import RetryNotAllowed
from application.infrastructure.repository import (
    IdempotencyConflict,
    PolicyUnavailable,
    screen_and_record,
)


class ScreeningBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: UUID
    transaction_id: UUID
    customer_id: UUID
    correlation_id: UUID
    product: Literal["GMT", "WIRE"]


def create_router(authenticate, provider, connect):
    router = APIRouter()

    @router.post("/internal/compliance/screen")
    def screen(
        body: ScreeningBody,
        principal=Depends(authenticate),
    ):
        if principal.product != body.product:
            raise HTTPException(
                status_code=403,
                detail="Product scope denied",
            )

        request = ScreeningRequest(
            operation_id=body.operation_id,
            transaction_id=body.transaction_id,
            customer_id=body.customer_id,
            correlation_id=body.correlation_id,
            product=body.product,
        )

        facts = provider.screen(request)

        try:
            decision_id, result = screen_and_record(
                connect(), request, facts
            )
        except (IdempotencyConflict, RetryNotAllowed):
            raise HTTPException(
                status_code=409,
                detail="Screening attempt conflict",
            ) from None
        except PolicyUnavailable:
            raise HTTPException(
                status_code=503,
                detail="Screening policy unavailable",
            ) from None

        return {
            "decision_id": str(decision_id),
            "operation_id": str(request.operation_id),
            "transaction_id": str(request.transaction_id),
            "correlation_id": str(request.correlation_id),
            "product": request.product,
            "decision": result.decision.value,
            "reason_code": result.reason_code,
            "policy_version": result.policy_version,
            "enhanced_screening": result.enhanced_screening,
            "may_proceed_to_fraud": result.may_proceed_to_fraud,
        }

    return router
