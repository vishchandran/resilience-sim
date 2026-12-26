"""Restricted customer banking forwarding routes."""

from uuid import UUID, uuid4

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from .banking_errors import ERRORS, problem

from .banking_responses import (
    InvalidUpstreamResponse,
    validate_success,
)

from ..domain.identity import (
    IdentityDomain,
    AuthenticationRejected,
    AuthorizationRejected,
    VerificationUnavailable,
)

from ..infrastructure.ledger_transport import (
    BEARER_TOKEN,
    CORRELATION_ID,
    UpstreamTimeout,
    UpstreamUnavailable,
    build_target,
)


def correlation_id(request):
    values = request.headers.getlist("x-correlation-id")

    if (
        len(values) == 1
        and CORRELATION_ID.fullmatch(values[0])
    ):
        return values[0]

    return str(uuid4())


def build_banking_router(authentication, transport):
    router = APIRouter(prefix="/api/v1/accounts")

    def forward(request, operation, account_id=None):
        correlation = correlation_id(request)

        headers = request.headers.getlist("authorization")

        if not headers:
            return problem(
                "AUTHENTICATION_REQUIRED",
                correlation,
            )

        if (
            len(headers) != 1
            or len(headers[0]) > 8199
            or not BEARER_TOKEN.fullmatch(headers[0])
        ):
            return problem(
                "AUTHENTICATION_REJECTED",
                correlation,
            )

        authorization = headers[0]
        token = authorization.split(" ", 1)[1]

        try:
            principal = authentication.authenticate(
                token,
                IdentityDomain.CUSTOMER,
                required_roles=("customer",),
            )

            if principal.domain != IdentityDomain.CUSTOMER:
                return problem(
                    "ACCESS_DENIED",
                    correlation,
                )

        except AuthenticationRejected:
            return problem(
                "AUTHENTICATION_REJECTED",
                correlation,
            )

        except AuthorizationRejected:
            return problem(
                "ACCESS_DENIED",
                correlation,
            )

        except VerificationUnavailable:
            return problem(
                "SERVICE_UNAVAILABLE",
                correlation,
            )

        except Exception:
            return problem(
                "INTERNAL_ERROR",
                correlation,
            )

        try:
            identifier = (
                UUID(account_id)
                if account_id is not None
                else None
            )

            query = tuple(
                request.query_params.multi_items()
            )

            build_target(
                operation,
                identifier,
                query,
            )

        except (ValueError, TypeError):
            return problem(
                "VALIDATION_FAILED",
                correlation,
            )

        if transport is None:
            return problem(
                "SERVICE_UNAVAILABLE",
                correlation,
            )

        try:
            result = transport.get(
                operation,
                authorization,
                correlation,
                account_id=identifier,
                query=query,
            )

        except UpstreamTimeout:
            return problem(
                "UPSTREAM_TIMEOUT",
                correlation,
            )

        except UpstreamUnavailable:
            return problem(
                "SERVICE_UNAVAILABLE",
                correlation,
            )

        except Exception:
            return problem(
                "INTERNAL_ERROR",
                correlation,
            )

        if result.status == 200:
            try:
                validate_success(
                    operation,
                    result.payload,
                    account_id=identifier,
                    query=query,
                )
            except InvalidUpstreamResponse:
                return problem(
                    "SERVICE_UNAVAILABLE",
                    correlation,
                )

            return JSONResponse(
                result.payload,
                headers={
                    "Cache-Control": "no-store",
                    "X-Correlation-ID": correlation,
                },
            )

        code = result.payload.get("code")

        if (
            not isinstance(code, str)
            or code not in ERRORS
            or ERRORS[code][0] != result.status
            or result.payload.get("status") != result.status
            or result.payload.get("correlation_id") != correlation
        ):
            return problem(
                "SERVICE_UNAVAILABLE",
                correlation,
            )

        return problem(
            code,
            correlation,
            retry_after=result.retry_after,
        )

    @router.get("")
    def accounts(request: Request):
        return forward(request, "accounts")

    @router.get("/{account_id}/balance")
    def balance(request: Request, account_id: str):
        return forward(
            request,
            "balance",
            account_id,
        )

    @router.get("/{account_id}/transactions")
    def transactions(request: Request, account_id: str):
        return forward(
            request,
            "transactions",
            account_id,
        )

    return router
