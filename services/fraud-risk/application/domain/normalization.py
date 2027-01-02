"""Deterministic synthetic risk exposure normalization."""

from decimal import Decimal, ROUND_HALF_UP
from types import MappingProxyType

from application.domain.events import validate_amount


NORMALIZATION_VERSION = "synthetic-cad-v1"
BASE_CURRENCY = "CAD"
PRECISION = Decimal("0.0001")

# Synthetic qualification rates, not executable FX quotes.
RATES = MappingProxyType({
    "CAD": Decimal("1.0000"),
    "USD": Decimal("1.3500"),
    "EUR": Decimal("1.4500"),
    "GBP": Decimal("1.7000"),
})


class NormalizationUnavailable(Exception):
    """No trusted normalization is available."""


def normalize_exposure(amount, currency):
    validate_amount(amount)

    if not isinstance(currency, str):
        raise NormalizationUnavailable(
            "Invalid currency"
        )

    rate = RATES.get(currency)

    if rate is None:
        raise NormalizationUnavailable(
            "Unsupported normalization currency"
        )

    normalized = (amount * rate).quantize(
        PRECISION,
        rounding=ROUND_HALF_UP,
    )

    validate_amount(normalized)

    return normalized
