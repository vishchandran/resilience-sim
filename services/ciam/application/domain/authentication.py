from dataclasses import dataclass


class AuthenticationRejected(Exception):
    pass


@dataclass(frozen=True)
class AuthenticationResult:
    access_token: str
    refresh_token: str
    expires_in: int
    refresh_expires_in: int
