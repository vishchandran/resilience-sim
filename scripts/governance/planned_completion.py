"""Time-phased planned effort using approved WBS dates."""

from datetime import date, timedelta
from decimal import Decimal


def working_days(start, end):
    """Inclusive Monday-Friday dates; no inferred holidays."""
    if end < start:
        raise ValueError("Baseline end precedes baseline start")

    return sum(
        (start + timedelta(days=i)).weekday() < 5
        for i in range((end - start).days + 1)
    )


def planned_effort(rows, asof):
    """Return full-precision planned effort for detailed WBS rows."""
    if isinstance(asof, str):
        asof = date.fromisoformat(asof)

    parents = {
        row["parent_id"]
        for row in rows
        if row.get("parent_id")
    }

    total = Decimal("0")

    for row in rows:
        if row["id"] in parents:
            continue

        effort = Decimal(str(row.get("baseline_hours") or 0))

        if effort < 0:
            raise ValueError(
                f"Negative baseline effort: {row['id']}"
            )

        if effort == 0:
            continue

        start = date.fromisoformat(row["baseline_start"])
        end = date.fromisoformat(row["baseline_end"])

        if end < start:
            raise ValueError(
                f"Invalid baseline dates: {row['id']}"
            )

        if asof < start:
            continue

        if asof >= end:
            total += effort
            continue

        duration = working_days(start, end)

        if duration == 0:
            raise ValueError(
                f"No approved working days: {row['id']}"
            )

        elapsed = working_days(start, asof)

        total += effort * Decimal(elapsed) / Decimal(duration)

    return total
