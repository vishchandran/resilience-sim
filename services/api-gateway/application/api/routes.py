import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from application.domain.identity import (
    AuthenticationRejected,
    AuthorizationRejected,
    IdentityDomain,
    VerificationUnavailable,
)


logger = logging.getLogger("gateway.authentication")


def build_router(authentication, keys):
    router = APIRouter()

    def authorize(request, domain, roles):
        try:
            headers = request.headers.getlist("authorization")

            if len(headers) != 1:
                raise AuthenticationRejected(
                    "Missing or ambiguous credentials"
                )

            scheme, separator, token = headers[0].partition(" ")

            if not separator or scheme.lower() != "bearer":
                raise AuthenticationRejected("Invalid authorization scheme")

            authentication.authenticate(token, domain, roles)

        except AuthenticationRejected:
            logger.info(
                "authentication_rejected domain=%s",
                domain.value,
            )

            return JSONResponse(
                status_code=401,
                content={"detail": "Authentication rejected"},
                headers={
                    "WWW-Authenticate": "Bearer",
                    "Cache-Control": "no-store",
                },
            )

        except AuthorizationRejected:
            logger.info(
                "authorization_rejected domain=%s",
                domain.value,
            )

            return JSONResponse(
                status_code=403,
                content={"detail": "Access denied"},
                headers={"Cache-Control": "no-store"},
            )

        except VerificationUnavailable:
            logger.warning(
                "verification_unavailable domain=%s",
                domain.value,
            )

            return JSONResponse(
                status_code=503,
                content={"detail": "Authentication unavailable"},
                headers={
                    "Cache-Control": "no-store",
                    "Retry-After": "5",
                },
            )

        logger.info(
            "authentication_accepted domain=%s",
            domain.value,
        )

        return JSONResponse(
            content={
                "status": "authorized",
                "identity_domain": domain.value,
            },
            headers={"Cache-Control": "no-store"},
        )

    @router.get("/validation/customer")
    def customer(request: Request):
        return authorize(
            request,
            IdentityDomain.CUSTOMER,
            ("customer",),
        )

    @router.get("/validation/workforce")
    def workforce(request: Request):
        return authorize(
            request,
            IdentityDomain.WORKFORCE,
            ("operator",),
        )

    @router.get("/health/live")
    def live():
        return {"status": "alive"}

    @router.get("/health/ready")
    def ready():
        available = keys.ready()

        return JSONResponse(
            status_code=200 if available else 503,
            content={
                "status": "ready" if available else "not_ready"
            },
        )

    return router
