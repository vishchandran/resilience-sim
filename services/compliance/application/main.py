"""Compliance runtime entry point."""

import os
import ssl

import uvicorn

from application.tls_protocol import VerifiedPeerH11Protocol

from application.authentication import (
    CERTIFICATE_PRODUCTS,
    read_credential,
)
from application.domain.provider import SyntheticScreeningProvider
from application.factory import create_app
from application.infrastructure.database import connect, required_file


def main():
    env = os.environ

    credentials = {
        product: read_credential(
            required_file(
                env,
                f"COMPLIANCE_{product}_CREDENTIAL_FILE",
            )
        )
        for product in ("GMT", "WIRE")
    }

    # No implicit low-risk customers.
    # Approved synthetic fixtures are injected during qualification.
    provider = SyntheticScreeningProvider({})

    certificate = required_file(
        env, "COMPLIANCE_TLS_CERT_FILE"
    )
    key = required_file(
        env, "COMPLIANCE_TLS_KEY_FILE"
    )
    client_ca = required_file(
        env, "COMPLIANCE_TLS_CLIENT_CA_FILE"
    )

    app = create_app(
        credentials,
        provider,
        connect,
        certificate_products=CERTIFICATE_PRODUCTS,
    )

    uvicorn.run(
        app,
        host=env.get("COMPLIANCE_BIND_HOST", "127.0.0.1"),
        port=8443,
        ssl_certfile=str(certificate),
        ssl_keyfile=str(key),
        ssl_ca_certs=str(client_ca),
        ssl_cert_reqs=ssl.CERT_REQUIRED,
        ssl_version=ssl.PROTOCOL_TLS_SERVER,
        proxy_headers=False,
        http=VerifiedPeerH11Protocol,
        ws="none",
        access_log=False,
        server_header=False,
    )


if __name__ == "__main__":
    main()
