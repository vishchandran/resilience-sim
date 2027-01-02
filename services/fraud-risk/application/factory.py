"""Fraud service application factory."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from application.api.routes import create_router
from application.authentication import create_authenticator


def create_app(credentials, provider, connect):
    app = FastAPI(
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    app.include_router(
        create_router(
            create_authenticator(credentials),
            provider,
            connect,
        )
    )

    @app.middleware("http")
    async def protect_response(request, call_next):
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse(
                status_code=503,
                content={"detail": "Fraud service unavailable"},
            )

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"

        return response

    return app
