"""FX service entry point requiring mutual TLS."""

import os
import ssl

import uvicorn

from application.authentication import read_credential
from application.factory import create_app
from application.tls_protocol import VerifiedPeerH11Protocol
from application.infrastructure.database import connect


def main():
    credentials = {
        "GMT": read_credential(
            os.environ["FX_PRICING_GMT_CREDENTIAL_FILE"]
        ),
        "WIRE": read_credential(
            os.environ["FX_PRICING_WIRE_CREDENTIAL_FILE"]
        ),
    }

    app = create_app(credentials, connect)

    uvicorn.run(
        app,
        host=os.environ.get(
            "FX_PRICING_HOST", "127.0.0.1"
        ),
        port=int(
            os.environ.get("FX_PRICING_PORT", "8443")
        ),
        ssl_certfile=os.environ[
            "FX_PRICING_TLS_CERT_FILE"
        ],
        ssl_keyfile=os.environ[
            "FX_PRICING_TLS_KEY_FILE"
        ],
        ssl_ca_certs=os.environ[
            "FX_PRICING_TLS_CLIENT_CA_FILE"
        ],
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
