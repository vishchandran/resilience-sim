"""Expose verified TLS peer certificates to FX Pricing."""

from uvicorn.protocols.http.h11_impl import H11Protocol


PEER_CERTIFICATE_SCOPE_KEY = "fx_pricing.verified_peer_certificate"


class VerifiedPeerH11Protocol(H11Protocol):
    """Attach connection-specific certificate evidence to HTTP scopes."""

    def connection_made(self, transport):
        super().connection_made(transport)

        ssl_object = transport.get_extra_info("ssl_object")
        certificate = (
            ssl_object.getpeercert()
            if ssl_object is not None
            else None
        )

        original_app = self.app

        async def certificate_bound_app(scope, receive, send):
            if scope.get("type") == "http":
                scope = dict(scope)
                scope[PEER_CERTIFICATE_SCOPE_KEY] = certificate

            await original_app(scope, receive, send)

        self.app = certificate_bound_app
