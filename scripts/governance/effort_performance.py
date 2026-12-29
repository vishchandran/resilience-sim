"""Executive delivery and effort performance presentation."""

from decimal import Decimal, ROUND_HALF_UP


def half_hour(value):
    value = Decimal(str(value))

    return (
        (value * 2).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        ) / 2
    )


def hours(value):
    return f"{half_hour(value):,.1f}h"


def variance_label(baseline, forecast):
    variance = (
        Decimal(str(baseline))
        - Decimal(str(forecast))
    )

    displayed = half_hour(abs(variance))

    if displayed == 0:
        return (
            "Forecast aligned with approved baseline",
            "#64748B",
        )

    if variance > 0:
        return (
            f"+{displayed:,.1f}h forecast saving "
            "against approved baseline",
            "#15803D",
        )

    return (
        f"+{displayed:,.1f}h forecast overrun "
        "against approved baseline",
        "#B91C1C",
    )


def effort_values(ctx):
    wbs = ctx["data"]["wbs"]

    parents = {
        r["parent_id"] for r in wbs
        if r["parent_id"]
    }

    baseline = sum(
        Decimal(r["baseline_hours"] or "0")
        for r in wbs
        if r["id"] not in parents
    )

    actual = Decimal(str(ctx["actual_effort"]))
    remaining = Decimal(
        str(ctx["program_remaining_effort"])
    )
    forecast = Decimal(
        str(ctx["program_forecast_effort"])
    )

    if baseline <= 0:
        raise ValueError("Invalid approved baseline")

    if min(actual, remaining, forecast) < 0:
        raise ValueError("Negative effort value")

    if abs(forecast - actual - remaining) > Decimal("0.000001"):
        raise ValueError(
            "Forecast does not reconcile to actual + remaining"
        )

    return baseline, forecast, actual, remaining


def render_effort(ctx, text, rect):
    baseline, forecast, actual, remaining = effort_values(ctx)

    scale = max(baseline, forecast, actual, remaining)

    measures = (
        ("Approved baseline", baseline, "#64748B"),
        ("Forecast effort", forecast, "#315F9B"),
        ("Actual effort consumed", actual, "#15803D"),
        ("Remaining effort", remaining, "#94A3B8"),
    )

    parts = []
    positions = (30, 108, 218, 296)

    for i, (label, value, color) in enumerate(measures):
        y = positions[i]

        parts.extend([
            text(24, y, label,
                 17, "#18344E", 600),
            text(636, y, hours(value),
                 21, "#18344E", 700, "end"),
            rect(24, y + 14, 612, 18,
                 "#E2E8F0", "none", 4),
        ])

        if value > 0:
            width = float(value / scale * 612)

            parts.append(
                rect(24, y + 14, width, 18,
                     color, "none", 4)
            )

        if i == 1:
            label, variance_color = variance_label(
                baseline, forecast
            )

            parts.append(
                text(24, y + 57, label,
                     15, variance_color, 600)
            )

    return parts
