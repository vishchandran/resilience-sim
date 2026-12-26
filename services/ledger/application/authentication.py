import jwt

from application.domain.identity import (
    ISSUER,
    MAX_TOKEN_BYTES,
    TOKEN_LIFETIME_SECONDS,
    AuthenticationRejected,
    AuthorizationRejected,
    Principal,
)


class AuthenticationService:
    def __init__(self, keys):
        self._keys = keys

    def authenticate(self, token, domain, required_roles=()):
        if (
            not isinstance(token, str)
            or not token
            or not token.isascii()
            or len(token) > MAX_TOKEN_BYTES
        ):
            raise AuthenticationRejected("Invalid access token")

        try:
            header = jwt.get_unverified_header(token)

            if (
                header.get("alg") != "RS256"
                or header.get("typ") != "JWT"
                or not isinstance(header.get("kid"), str)
                or any(
                    field in header
                    for field in (
                        "jku", "jwk", "x5u", "x5c", "crit"
                    )
                )
            ):
                raise AuthenticationRejected("Invalid token header")

            key = self._keys.get(header["kid"])

            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                issuer=ISSUER,
                audience=domain.audience,
                options={
                    "strict_aud": True,
                    "require": [
                        "iss", "sub", "aud", "iat", "exp",
                        "identity_domain", "roles", "sid", "jti",
                    ],
                },
            )

        except (jwt.PyJWTError, TypeError, ValueError, OverflowError) as error:
            raise AuthenticationRejected(
                "Access token rejected"
            ) from error

        if claims["identity_domain"] != domain.value:
            raise AuthenticationRejected("Identity domain rejected")

        for field in ("sub", "sid", "jti"):
            if (
                not isinstance(claims[field], str)
                or not claims[field]
                or len(claims[field]) > 256
            ):
                raise AuthenticationRejected("Invalid identity claim")

        issued = claims["iat"]
        expires = claims["exp"]

        if (
            type(issued) is not int
            or type(expires) is not int
            or not 0 < expires - issued <= TOKEN_LIFETIME_SECONDS
        ):
            raise AuthenticationRejected("Invalid token lifetime")

        roles = claims["roles"]

        if (
            not isinstance(roles, list)
            or len(roles) > 32
            or not all(
                isinstance(role, str)
                and 0 < len(role) <= 64
                for role in roles
            )
        ):
            raise AuthenticationRejected("Invalid authorization claims")

        if not set(required_roles).issubset(roles):
            raise AuthorizationRejected("Insufficient permissions")

        return Principal(
            subject=claims["sub"],
            domain=domain,
            roles=tuple(roles),
            session_id=claims["sid"],
            token_id=claims["jti"],
        )
