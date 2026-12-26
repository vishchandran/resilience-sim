"""Fail-closed TLS startup for Python banking services."""

import argparse
import os
import ssl

from pathlib import Path


class StartupConfigurationError(RuntimeError):
    """Required secure startup configuration is invalid."""


def required_file(environment, name):
    value = environment.get(name)

    if not value:
        raise StartupConfigurationError(
            f"Required configuration missing: {name}"
        )

    path = Path(value)

    try:
        if not path.is_file():
            raise OSError("Not a regular file")

        with path.open("rb") as stream:
            if not stream.read(1):
                raise OSError("Empty file")

    except OSError:
        raise StartupConfigurationError(
            f"Required TLS file unavailable: {name}"
        ) from None

    return str(path)


def tls_configuration(component, environment):
    if component not in ("gateway", "ledger"):
        raise StartupConfigurationError(
            "Unsupported service component"
        )

    certificate = required_file(
        environment, "SERVICE_TLS_CERT_FILE"
    )

    private_key = required_file(
        environment, "SERVICE_TLS_KEY_FILE"
    )

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2

    options = {
        "ssl_certfile": certificate,
        "ssl_keyfile": private_key,
        "ssl_version": ssl.PROTOCOL_TLS_SERVER,
        "ssl_cert_reqs": ssl.CERT_NONE,
    }

    try:
        context.load_cert_chain(
            certificate,
            private_key,
        )

        if component == "ledger":
            client_ca = required_file(
                environment,
                "SERVICE_TLS_CLIENT_CA_FILE",
            )

            context.load_verify_locations(
                cafile=client_ca
            )

            context.verify_mode = ssl.CERT_REQUIRED

            options.update({
                "ssl_ca_certs": client_ca,
                "ssl_cert_reqs": ssl.CERT_REQUIRED,
            })

    except (OSError, ValueError):
        raise StartupConfigurationError(
            "TLS certificate configuration rejected"
        ) from None

    return options


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "component",
        choices=("gateway", "ledger"),
    )

    arguments = parser.parse_args()

    try:
        options = tls_configuration(
            arguments.component,
            os.environ,
        )

    except StartupConfigurationError as error:
        parser.exit(
            78,
            f"Secure startup rejected: {error}\n",
        )

    import uvicorn

    ledger = arguments.component == "ledger"

    config = uvicorn.Config(
        (
            "application.main:create_app"
            if ledger
            else "application.main:app"
        ),
        factory=ledger,
        host="0.0.0.0",  # nosec B104 - container listener
        port=8080,
        proxy_headers=False,
        **options,
    )

    config.load()

    if not isinstance(config.ssl, ssl.SSLContext):
        raise StartupConfigurationError(
            "TLS context was not established"
        )

    config.ssl.minimum_version = ssl.TLSVersion.TLSv1_2

    if ledger:
        if config.ssl.verify_mode != ssl.CERT_REQUIRED:
            raise StartupConfigurationError(
                "Ledger client authentication not enforced"
            )

    uvicorn.Server(config).run()


if __name__ == "__main__":
    main()
