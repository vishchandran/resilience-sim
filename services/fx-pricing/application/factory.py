"""Secure FX application composition."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from application.authentication import (
    CERTIFICATE_PRODUCTS,
    create_authenticator,
)

from application.api.routes import create_router


def create_app(
    credentials,
    connect,
    certificate_products=None,
):
    app = FastAPI(
        title="FX Pricing",
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    authenticate = create_authenticator(
        credentials,
        (
            CERTIFICATE_PRODUCTS
            if certificate_products is None
            else certificate_products
        ),
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        request: Request,
        exc: RequestValidationError,
    ):
        return JSONResponse(
            status_code=422,
            content={"detail": "VALIDATION_FAILED"},
        )

    @app.middleware("http")
    async def secure_response(
        request: Request, call_next
    ):
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse(
                status_code=503,
                content={"detail": "SERVICE_UNAVAILABLE"},
            )

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"

        return response

    app.include_router(
        create_router(authenticate, connect)
    )

    return app
