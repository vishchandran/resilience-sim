"""Product-scoped internal service authentication."""

import hmac
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, Request, Security

from application.tls_protocol import PEER_CERTIFICATE_SCOPE_KEY
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


@dataclass(frozen=True)
class ServicePrincipal:
    product: str


def read_credential(path):
    with Path(path).open("rb") as stream:
        value = stream.read(4097)

    if len(value) > 4096:
        raise ValueError("Service credential exceeds size limit")

    value = value.strip()

    if len(value) < 32:
        raise ValueError("Service credential is too short")

    return value


CERTIFICATE_PRODUCTS = {
    "gmt-01.ca.dev.resilience.internal": "GMT",
    "gmt-02.ca.dev.resilience.internal": "GMT",
    "wire-01.ca.dev.resilience.internal": "WIRE",
}


def peer_certificate_product(request, certificate_products):
    certificate = request.scope.get(
        PEER_CERTIFICATE_SCOPE_KEY
    )

    if not certificate:
        raise HTTPException(
            status_code=401,
            detail="Client certificate required",
        )

    sans = {
        value
        for kind, value in certificate.get("subjectAltName", ())
        if kind == "DNS"
    }

    if len(sans) != 1:
        raise HTTPException(
            status_code=403,
            detail="Client certificate identity rejected",
        )

    identity = next(iter(sans))
    product = certificate_products.get(identity)

    if product not in {"GMT", "WIRE"}:
        raise HTTPException(
            status_code=403,
            detail="Client certificate identity rejected",
        )

    return product


def create_authenticator(credentials, certificate_products):
    if set(credentials) != {"GMT", "WIRE"}:
        raise ValueError("Both product credentials are required")

    if any(
        not isinstance(value, bytes) or len(value) < 32
        for value in credentials.values()
    ):
        raise ValueError("Invalid service credentials")

    if hmac.compare_digest(
        credentials["GMT"], credentials["WIRE"]
    ):
        raise ValueError("Product credentials must be distinct")

    bearer = HTTPBearer(auto_error=False)

    def authenticate(
        request: Request,
        supplied: HTTPAuthorizationCredentials = Security(bearer),
    ):
        certificate_product = peer_certificate_product(
            request, certificate_products
        )

        if supplied is None:
            raise HTTPException(
                status_code=401,
                detail="Service authentication required",
            )

        token = supplied.credentials.encode("utf-8")

        matches = [
            product
            for product, expected in credentials.items()
            if hmac.compare_digest(token, expected)
        ]

        if len(matches) != 1:
            raise HTTPException(
                status_code=401,
                detail="Service authentication failed",
            )

        if matches[0] != certificate_product:
            raise HTTPException(
                status_code=403,
                detail="Certificate and credential product mismatch",
            )

        return ServicePrincipal(product=matches[0])

    return authenticate
