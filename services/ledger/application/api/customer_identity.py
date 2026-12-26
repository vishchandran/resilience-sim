"""Ledger-specific customer identity enforcement."""

from uuid import UUID

from ..domain.identity import (
    AuthenticationRejected,
    IdentityDomain,
)


class CustomerIdentity:
    """Resolve customer identity exclusively from verified JWTs."""

    def __init__(self, authentication):
        self._authentication = authentication

    def resolve(self, authorization_headers):
        if not isinstance(
            authorization_headers,
            (tuple, list),
        ):
            raise AuthenticationRejected()

        if len(authorization_headers) != 1:
            raise AuthenticationRejected()

        header = authorization_headers[0]

        if not isinstance(header, str):
            raise AuthenticationRejected()

        if len(header) > 8192 + 7:
            raise AuthenticationRejected()

        parts = header.split(" ")

        if (
            len(parts) != 2
            or parts[0].lower() != "bearer"
            or not parts[1]
            or any(
                char.isspace()
                for char in parts[1]
            )
        ):
            raise AuthenticationRejected()

        principal = self._authentication.authenticate(
            parts[1],
            IdentityDomain.CUSTOMER,
            required_roles=("customer",),
        )

        if principal.domain != IdentityDomain.CUSTOMER:
            raise AuthenticationRejected()

        try:
            customer_id = UUID(principal.subject)
        except (
            ValueError,
            TypeError,
            AttributeError,
        ):
            raise AuthenticationRejected() from None

        if (
            customer_id.int == 0
            or str(customer_id) != principal.subject
        ):
            raise AuthenticationRejected()

        return customer_id
