"""Authenticated customer account read endpoints."""

from uuid import UUID

from fastapi import APIRouter, Request

from ..account_service import (
    AccountNotFound,
    InvalidAccountRequest,
)
from ..domain.identity import (
    AuthenticationRejected,
    AuthorizationRejected,
    VerificationUnavailable,
)
from ..pagination import InvalidCursor

from .errors import BankingHTTPError
from .serialization import (
    serialize_account_list,
    serialize_balance,
    serialize_history,
)


def build_router(service, identity, cursor_codec):
    router = APIRouter(prefix="/api/v1/accounts")

    def customer(request):
        headers = request.headers.getlist(
            "authorization"
        )

        if not headers:
            raise BankingHTTPError(
                "AUTHENTICATION_REQUIRED"
            )

        try:
            return identity.resolve(headers)

        except AuthenticationRejected:
            raise BankingHTTPError(
                "AUTHENTICATION_REJECTED"
            ) from None

        except AuthorizationRejected:
            raise BankingHTTPError(
                "ACCESS_DENIED"
            ) from None

        except VerificationUnavailable:
            raise BankingHTTPError(
                "SERVICE_UNAVAILABLE"
            ) from None

    def account_identifier(value):
        try:
            return UUID(value)

        except (ValueError, TypeError, AttributeError):
            raise BankingHTTPError(
                "VALIDATION_FAILED"
            ) from None

    def validate_query(request, allowed):
        query = request.query_params

        for name in query:
            if (
                name not in allowed
                or len(query.getlist(name)) != 1
            ):
                raise BankingHTTPError(
                    "VALIDATION_FAILED"
                )

    @router.get("")
    def list_accounts(request: Request):
        customer_id = customer(request)

        validate_query(request, set())

        return serialize_account_list(
            service.list_accounts(customer_id)
        )

    @router.get("/{account_id}/balance")
    def get_balance(
        request: Request,
        account_id: str,
    ):
        customer_id = customer(request)

        validate_query(request, set())

        identifier = account_identifier(account_id)

        try:
            result = service.get_balance(
                customer_id,
                identifier,
            )

        except AccountNotFound:
            raise BankingHTTPError(
                "RESOURCE_NOT_FOUND"
            ) from None

        except InvalidAccountRequest:
            raise BankingHTTPError(
                "VALIDATION_FAILED"
            ) from None

        return serialize_balance(result)

    @router.get("/{account_id}/transactions")
    def get_history(
        request: Request,
        account_id: str,
    ):
        customer_id = customer(request)

        validate_query(
            request,
            {"limit", "cursor"},
        )

        identifier = account_identifier(account_id)

        raw_limit = request.query_params.get(
            "limit", "25"
        )

        if (
            not raw_limit.isascii()
            or not raw_limit.isdecimal()
            or len(raw_limit) > 3
        ):
            raise BankingHTTPError(
                "VALIDATION_FAILED"
            )

        limit = int(raw_limit)

        if not 1 <= limit <= 100:
            raise BankingHTTPError(
                "VALIDATION_FAILED"
            )

        cursor = request.query_params.get("cursor")

        boundary = None

        try:
            if cursor is not None:
                boundary = cursor_codec.decode(
                    cursor,
                    customer_id,
                    identifier,
                )

            page = service.get_history(
                customer_id,
                identifier,
                limit,
                boundary,
            )

        except AccountNotFound:
            raise BankingHTTPError(
                "RESOURCE_NOT_FOUND"
            ) from None

        except (InvalidCursor, InvalidAccountRequest):
            raise BankingHTTPError(
                "VALIDATION_FAILED"
            ) from None

        return serialize_history(
            page,
            customer_id,
            identifier,
            cursor_codec,
        )

    return router
