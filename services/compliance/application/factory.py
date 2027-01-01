"""Compliance application composition."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from application.api.routes import create_router
from application.authentication import create_authenticator


def create_app(
    credentials, provider, connect, certificate_products
):
    app = FastAPI(
        title="Compliance",
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    authenticate = create_authenticator(
        credentials, certificate_products
    )

    app.include_router(
        create_router(authenticate, provider, connect)
    )

    @app.middleware("http")
    async def secure_response(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse(
                status_code=503,
                content={"detail": "Compliance unavailable"},
            )

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"

        return response

    return app
