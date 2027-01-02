"""Certificate-bound internal service authentication."""

from dataclasses import dataclass
from hmac import compare_digest

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.tls_protocol import (
    PEER_CERTIFICATE_SCOPE_KEY,
)


CERTIFICATE_ROLES = {
    "gmt-01.ca.dev.resilience.internal": "GMT",
    "gmt-02.ca.dev.resilience.internal": "GMT",
    "wire-01.ca.dev.resilience.internal": "WIRE",
    "compliance-01.ca.dev.resilience.internal": "COMPLIANCE",
}


@dataclass(frozen=True)
class ServicePrincipal:
    role: str


def create_authenticator(credentials):
    required = {"GMT", "WIRE", "COMPLIANCE"}

    if set(credentials) != required:
        raise ValueError("Invalid credential configuration")

    if any(
        not isinstance(value, bytes) or len(value) < 32
        for value in credentials.values()
    ):
        raise ValueError("Invalid service credential")

    if len(set(credentials.values())) != len(required):
        raise ValueError("Service credentials must be distinct")

    bearer = HTTPBearer(auto_error=False)

    def authenticate(
        request: Request,
        authorization: HTTPAuthorizationCredentials = Depends(bearer),
    ):
        certificate = request.scope.get(
            PEER_CERTIFICATE_SCOPE_KEY
        )

        if not certificate or authorization is None:
            raise HTTPException(status_code=401)

        names = {
            value
            for kind, value in certificate.get(
                "subjectAltName", ()
            )
            if kind == "DNS"
        }

        if len(names) != 1:
            raise HTTPException(status_code=403)

        role = CERTIFICATE_ROLES.get(
            next(iter(names))
        )

        if role is None:
            raise HTTPException(status_code=403)

        supplied = authorization.credentials.encode()

        if not compare_digest(
            supplied, credentials[role]
        ):
            raise HTTPException(status_code=401)

        return ServicePrincipal(role)

    return authenticate
