import os
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from application.api.routes import build_router
from application.authentication import AuthenticationService
from application.domain.identity import IdentityDomain
from application.infrastructure.database import Database
from application.infrastructure.passwords import PasswordSecurity
from application.infrastructure.tokens import TokenSecurity


def trusted_origin(variable):
    value = os.environ[variable]
    parsed = urlsplit(value)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Invalid trusted HTTPS origin")

    return value


def create_app():
    database = Database(
        host=os.environ["CIAM_DB_HOST"],
        database=os.environ.get("CIAM_DB_NAME", "ciam"),
        username=os.environ["CIAM_DB_USER"],
        password_file=os.environ["CIAM_DB_PASSWORD_FILE"],
        port=int(os.environ.get("CIAM_DB_PORT", "5432")),
    )

    tokens = TokenSecurity(
        os.environ["CIAM_SIGNING_KEY_FILE"]
    )

    passwords = PasswordSecurity()

    authentication = AuthenticationService(
        database, passwords, tokens
    )

    origins = {
        IdentityDomain.CUSTOMER: trusted_origin(
            "CIAM_CUSTOMER_ORIGIN"
        ),
        IdentityDomain.WORKFORCE: trusted_origin(
            "CIAM_WORKFORCE_ORIGIN"
        ),
    }

    if len(set(origins.values())) != 2:
        raise ValueError("Identity origins must be distinct")

    @asynccontextmanager
    async def lifespan(application):
        yield

    application = FastAPI(
        title="Resilience Simulation CIAM",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @application.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request,
        exception: RequestValidationError,
    ):
        return JSONResponse(
            status_code=422,
            content={"detail": "Invalid request"},
            headers={"Cache-Control": "no-store"},
        )

    application.include_router(
        build_router(
            authentication, database, tokens, origins
        )
    )

    return application


app = create_app()
