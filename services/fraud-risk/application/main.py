"""Mutual TLS entry point for the fraud service."""

import os
import ssl
from pathlib import Path

import uvicorn

from application.domain.profile_provider import (
    SyntheticProfileProvider,
)
from application.factory import create_app
from application.infrastructure.database import connect
from application.tls_protocol import VerifiedPeerH11Protocol


def credential(role):
    path = Path(
        os.environ[
            f"FRAUD_RISK_{role}_CREDENTIAL_FILE"
        ]
    )

    with path.open("rb") as handle:
        value = handle.read(4097)

    if len(value) > 4096:
        raise ValueError("Credential exceeds limit")

    return value.strip()


def main():
    credentials = {
        role: credential(role)
        for role in ("GMT", "WIRE", "COMPLIANCE")
    }

    app = create_app(
        credentials,
        SyntheticProfileProvider({}),
        connect,
    )

    uvicorn.run(
        app,
        host=os.environ.get(
            "FRAUD_RISK_BIND_HOST", "127.0.0.1"
        ),
        port=8443,
        ssl_certfile=os.environ[
            "FRAUD_RISK_TLS_CERT_FILE"
        ],
        ssl_keyfile=os.environ[
            "FRAUD_RISK_TLS_KEY_FILE"
        ],
        ssl_ca_certs=os.environ[
            "FRAUD_RISK_TLS_CLIENT_CA_FILE"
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
