"""Internal FX API for authenticated payment services."""

from decimal import Decimal
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr

from application.domain.quotation import (
    PaymentDetails,
    PricingUnavailable,
    QuoteExpired,
    QuoteMismatch,
)

from application.infrastructure.quote_repository import (
    QuoteConflict,
    persist_quote,
)

from application.infrastructure.confirmation_repository import (
    ConfirmationRequest,
    confirm_quote,
)


class PaymentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: UUID
    source_account_id: UUID
    product: StrictStr
    source_currency: StrictStr
    target_currency: StrictStr
    source_amount: StrictStr
    beneficiary_name: StrictStr
    beneficiary_account: StrictStr
    beneficiary_country: StrictStr
    payment_purpose: StrictStr
    bank_identifier: StrictStr | None = None
    beneficiary_address: StrictStr | None = None

    def domain(self):
        if not re.fullmatch(
            r"(?:[1-9][0-9]{0,15}\.[0-9]{4}|"
            r"0\.(?!0000)[0-9]{4})",
            self.source_amount,
        ):
            raise ValueError("Invalid monetary representation")

        values = self.model_dump()
        values["source_amount"] = Decimal(
            self.source_amount
        )

        return PaymentDetails(**values)


class QuoteBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: UUID
    payment: PaymentBody
    previous_quote_id: UUID | None = None


class ConfirmationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: UUID
    quote_id: UUID
    transaction_id: UUID
    payment: PaymentBody
    confirmed: StrictBool


def authorize_product(principal, product):
    if principal.product != product:
        raise HTTPException(
            status_code=403,
            detail="ACCESS_DENIED",
        )


def create_router(authenticate, connect):
    router = APIRouter()

    @router.post("/internal/fx/quotes")
    def create(body: QuoteBody, principal=Depends(authenticate)):
        authorize_product(principal, body.payment.product)

        try:
            details = body.payment.domain()

            connection = connect()

            try:
                quote = persist_quote(
                    connection,
                    body.operation_id,
                    details,
                    previous_quote_id=body.previous_quote_id,
                )
            finally:
                connection.close()

            return quote.response()

        except QuoteConflict:
            raise HTTPException(
                status_code=409,
                detail="QUOTE_CONFLICT",
            ) from None

        except PricingUnavailable:
            raise HTTPException(
                status_code=503,
                detail="PRICING_UNAVAILABLE",
            ) from None

        except ValueError:
            raise HTTPException(
                status_code=422,
                detail="VALIDATION_FAILED",
            ) from None

    @router.post("/internal/fx/confirm")
    def confirm(
        body: ConfirmationBody,
        principal=Depends(authenticate),
    ):
        authorize_product(principal, body.payment.product)

        try:
            request = ConfirmationRequest(
                operation_id=body.operation_id,
                quote_id=body.quote_id,
                transaction_id=body.transaction_id,
                details=body.payment.domain(),
                confirmed=body.confirmed,
            )

            connection = connect()

            try:
                result = confirm_quote(connection, request)
            finally:
                connection.close()

            return {
                "confirmation_id": str(
                    result.confirmation_id
                ),
                "operation_id": str(result.operation_id),
                "quote_id": str(result.quote_id),
                "transaction_id": str(result.transaction_id),
                "confirmed_at": result.confirmed_at.isoformat(),
            }

        except QuoteExpired:
            raise HTTPException(
                status_code=409,
                detail="QUOTE_EXPIRED",
            ) from None

        except QuoteConflict:
            raise HTTPException(
                status_code=409,
                detail="QUOTE_CONFLICT",
            ) from None

        except QuoteMismatch:
            raise HTTPException(
                status_code=422,
                detail="QUOTE_VALIDATION_FAILED",
            ) from None

        except ValueError:
            raise HTTPException(
                status_code=422,
                detail="VALIDATION_FAILED",
            ) from None

    return router
