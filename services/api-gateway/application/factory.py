import os

from fastapi import FastAPI

from application.api.routes import build_router
from application.authentication import AuthenticationService
from application.infrastructure.jwks import JWKSCache
from application.infrastructure.transport import JWKSFetcher


from .api.banking_routes import build_banking_router
from .ledger_configuration import configure_ledger_transport


_UNSET = object()


def create_app(fetch=None, ledger_transport=_UNSET):
    if ledger_transport is _UNSET:
        ledger_transport = configure_ledger_transport()

    if fetch is None:
        fetch = JWKSFetcher(
            origin=os.environ["GATEWAY_CIAM_ORIGIN"],
            ca_file=os.environ.get("GATEWAY_CIAM_CA_FILE"),
        )

    keys = JWKSCache(fetch)
    authentication = AuthenticationService(keys)

    application = FastAPI(
        title="Resilience Simulation API Gateway",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    application.include_router(
        build_router(authentication, keys)
    )

    application.include_router(
        build_banking_router(
            authentication, ledger_transport
        )
    )

    return application
