from enum import Enum


class IdentityDomain(str, Enum):
    CUSTOMER = "customer"
    WORKFORCE = "workforce"

    @property
    def audience(self) -> str:
        return {
            IdentityDomain.CUSTOMER: "banking-api",
            IdentityDomain.WORKFORCE: "workforce-api",
        }[self]


ISSUER = "resilience-sim-ciam"
ACCESS_TOKEN_TTL_SECONDS = 900
SESSION_TTL_SECONDS = 28800
