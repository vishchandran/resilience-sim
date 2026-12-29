"""Prevent unsupported contingency accounting publication."""

from decimal import Decimal
from datetime import date


def validated_utilization(records, asof):
    seen = set()
    utilized = Decimal("0")

    for row in records:
        identifier = row["id"]

        if not identifier or identifier in seen:
            raise ValueError("Invalid contingency identity")

        seen.add(identifier)

        if row["status"].strip().lower() != "approved":
            continue

        amount = Decimal(row["amount"])

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Invalid approved contingency amount")

        if not row["approval_ref"].strip():
            raise ValueError("Missing contingency approval reference")

        if date.fromisoformat(row["date"]) > asof:
            raise ValueError("Future-dated contingency approval")

        utilized += amount

    if utilized != 0:
        raise ValueError(
            "Nonzero contingency utilization requires "
            "authorized expenditure and forecast reconciliation"
        )

    return utilized
