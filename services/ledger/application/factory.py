"""Dependency-injected ledger HTTP application."""

import logging
import re

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as DatabaseTimeout

from .api.errors import (
    BankingHTTPError,
    problem_response,
)
from .api.routes import build_router

LOGGER = logging.getLogger(__name__)

CORRELATION_ID = re.compile(
    r"[A-Za-z0-9._-]{1,128}"
)


def create_app(service, identity, cursor_codec):
    app = FastAPI(
        title="Account Ledger",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        debug=False,
    )

    @app.middleware("http")
    async def request_boundary(
        request: Request,
        call_next,
    ):
        supplied = request.headers.getlist(
            "x-correlation-id"
        )

        if (
            len(supplied) == 1
            and CORRELATION_ID.fullmatch(supplied[0])
        ):
            correlation = supplied[0]
        else:
            correlation = str(uuid4())

        request.state.correlation_id = correlation

        try:
            response = await call_next(request)

        except (OperationalError, DatabaseTimeout):
            LOGGER.warning(
                "Ledger database unavailable; correlation=%s",
                correlation,
            )

            response = problem_response(
                "SERVICE_UNAVAILABLE",
                correlation,
            )

        except Exception:
            LOGGER.error(
                "Ledger request failed; correlation=%s",
                correlation,
            )

            response = problem_response(
                "INTERNAL_ERROR",
                correlation,
            )

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Correlation-ID"] = correlation

        return response

    @app.exception_handler(BankingHTTPError)
    async def banking_error(request, exc):
        return problem_response(
            exc.code,
            request.state.correlation_id,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return problem_response(
            "VALIDATION_FAILED",
            request.state.correlation_id,
        )

    app.include_router(
        build_router(
            service,
            identity,
            cursor_codec,
        )
    )

    return app
