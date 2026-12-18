from typing import Annotated

import psycopg
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr

from application.domain.authentication import AuthenticationRejected
from application.domain.identity import IdentityDomain
from application.infrastructure.passwords import (
    AuthenticationCapacityError,
)


class LoginRequest(BaseModel):
    username: Annotated[str, Field(min_length=1, max_length=128)]
    password: Annotated[
        SecretStr, Field(min_length=1, max_length=256)
    ]


def build_router(authentication, database, tokens, origins):
    router = APIRouter()

    def validate_origin(request, domain):
        if request.headers.get("origin") != origins[domain]:
            raise HTTPException(
                status_code=403,
                detail="Request origin rejected",
            )

    def cookie_name(domain):
        return f"__Secure-ciam-{domain.value}-refresh"

    def cookie_path(domain):
        return f"/auth/{domain.value}"

    def clear_cookie(response, domain):
        response.delete_cookie(
            key=cookie_name(domain),
            path=cookie_path(domain),
            secure=True,
            httponly=True,
            samesite="strict",
        )

    def token_response(result, domain):
        response = JSONResponse(
            content={
                "access_token": result.access_token,
                "token_type": "Bearer",
                "expires_in": result.expires_in,
            },
            headers={
                "Cache-Control": "no-store",
                "Pragma": "no-cache",
            },
        )

        response.set_cookie(
            key=cookie_name(domain),
            value=result.refresh_token,
            max_age=result.refresh_expires_in,
            path=cookie_path(domain),
            secure=True,
            httponly=True,
            samesite="strict",
        )

        return response

    def rejection(domain, clear=False):
        response = JSONResponse(
            status_code=401,
            content={"detail": "Authentication rejected"},
            headers={"Cache-Control": "no-store"},
        )

        if clear:
            clear_cookie(response, domain)

        return response

    def unavailable():
        return JSONResponse(
            status_code=503,
            content={"detail": "Authentication unavailable"},
            headers={
                "Cache-Control": "no-store",
                "Retry-After": "2",
            },
        )

    @router.post("/auth/{domain}/login")
    def login(
        domain: IdentityDomain,
        payload: LoginRequest,
        request: Request,
    ):
        validate_origin(request, domain)

        try:
            result = authentication.login(
                domain,
                payload.username,
                payload.password.get_secret_value(),
            )
            return token_response(result, domain)

        except AuthenticationRejected:
            return rejection(domain)

        except AuthenticationCapacityError:
            return JSONResponse(
                status_code=429,
                content={"detail": "Authentication capacity reached"},
                headers={
                    "Retry-After": "2",
                    "Cache-Control": "no-store",
                },
            )

        except psycopg.Error:
            return unavailable()

    @router.post("/auth/{domain}/refresh")
    def refresh(domain: IdentityDomain, request: Request):
        validate_origin(request, domain)

        credential = request.cookies.get(cookie_name(domain))

        if not credential or len(credential) > 128:
            return rejection(domain, clear=True)

        try:
            result = authentication.refresh(
                domain, credential
            )
            return token_response(result, domain)

        except AuthenticationRejected:
            return rejection(domain, clear=True)

        except psycopg.Error:
            return unavailable()

    @router.post("/auth/{domain}/logout")
    def logout(domain: IdentityDomain, request: Request):
        validate_origin(request, domain)

        credential = request.cookies.get(cookie_name(domain))

        if not credential or len(credential) > 128:
            return rejection(domain, clear=True)

        try:
            authentication.logout(domain, credential)

        except AuthenticationRejected:
            return rejection(domain, clear=True)

        except psycopg.Error:
            response = unavailable()
            clear_cookie(response, domain)
            return response

        response = Response(
            status_code=204,
            headers={"Cache-Control": "no-store"},
        )

        clear_cookie(response, domain)
        return response

    @router.get("/.well-known/jwks.json")
    def jwks():
        return JSONResponse(
            content=tokens.jwks(),
            headers={"Cache-Control": "public, max-age=60"},
        )

    @router.get("/health/live")
    def live():
        return {"status": "alive"}

    @router.get("/health/ready")
    def ready():
        if not database.ready():
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready"},
            )

        return {"status": "ready"}

    return router
