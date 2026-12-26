from dataclasses import dataclass
from enum import Enum


ISSUER = "resilience-sim-ciam"
TOKEN_LIFETIME_SECONDS = 900
MAX_TOKEN_BYTES = 8192


class IdentityDomain(str, Enum):
    CUSTOMER = "customer"
    WORKFORCE = "workforce"

    @property
    def audience(self):
        return {
            IdentityDomain.CUSTOMER: "banking-api",
            IdentityDomain.WORKFORCE: "workforce-api",
        }[self]


class AuthenticationRejected(Exception):
    pass


class AuthorizationRejected(Exception):
    pass


class VerificationUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Principal:
    subject: str
    domain: IdentityDomain
    roles: tuple[str, ...]
    session_id: str
    token_id: str
