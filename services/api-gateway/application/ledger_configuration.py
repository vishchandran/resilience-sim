"""Optional, fail-closed ledger upstream configuration."""

import os

from .infrastructure.ledger_transport import LedgerTransport


VARIABLES = (
    "GATEWAY_LEDGER_ORIGIN",
    "GATEWAY_LEDGER_CA_FILE",
    "GATEWAY_LEDGER_CLIENT_CERT_FILE",
    "GATEWAY_LEDGER_CLIENT_KEY_FILE",
)


class LedgerConfigurationError(ValueError):
    """Invalid gateway ledger upstream configuration."""


def configure_ledger_transport(environment=None):
    env = os.environ if environment is None else environment

    if not any(name in env for name in VARIABLES):
        return None

    values = []

    for name in VARIABLES:
        value = env.get(name)

        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
        ):
            raise LedgerConfigurationError(
                f"Missing or invalid configuration: {name}"
            )

        values.append(value)

    try:
        return LedgerTransport(*values)

    except (OSError, ValueError, TypeError):
        raise LedgerConfigurationError(
            "Invalid ledger upstream TLS configuration"
        ) from None
