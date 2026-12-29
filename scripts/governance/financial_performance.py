"""Executive modeled financial performance."""

from decimal import Decimal, ROUND_HALF_UP


GREEN = "#15803D"
BLUE = "#315F9B"
NAVY = "#18344E"
SLATE = "#64748B"
LIGHT_SLATE = "#94A3B8"
RED = "#B91C1C"
TRACK = "#E2E8F0"


def decimal(value):
    return Decimal(str(value))


def money(value):
    rounded = decimal(value).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )

    return f"${rounded:,.0f}"


def percentage(value):
    return f"{decimal(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP):.0f}%"


def financial_values(ctx):
    approved = ctx["program"][
        "approved_v2_financial_baseline"
    ]

    funding = decimal(
        approved["approved_funding_envelope"]
    )

    baseline = decimal(ctx["base_cost"])
    forecast = decimal(ctx["forecast"])
    actual = decimal(ctx["spent"])
    reserve = decimal(ctx["reserve"])
    utilized = decimal(ctx["drawn"])

    remaining = forecast - actual
    available_reserve = reserve - utilized

    values = (
        funding, baseline, forecast, actual,
        remaining, reserve, utilized,
        available_reserve,
    )

    if min(values) < 0:
        raise ValueError(
            "Invalid negative financial component"
        )

    if funding <= 0 or baseline <= 0:
        raise ValueError(
            "Invalid approved financial baseline"
        )

    if utilized > reserve:
        raise ValueError(
            "Reserve utilization exceeds authorization"
        )

    # Approved reserve utilization must be reflected
    # in modeled costs before funding is reconciled.
    required = forecast + available_reserve
    headroom = funding - required

    return {
        "funding": funding,
        "baseline": baseline,
        "forecast": forecast,
        "actual": actual,
        "remaining": remaining,
        "reserve": reserve,
        "utilized": utilized,
        "available_reserve": available_reserve,
        "required": required,
        "headroom": headroom,
    }


def variance_label(baseline, forecast):
    variance = baseline - forecast

    rounded = abs(variance).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )

    if rounded == 0:
        return (
            "Forecast aligned with approved cost baseline",
            SLATE,
        )

    if variance > 0:
        return (
            f"+{money(variance)} forecast saving "
            "against approved cost baseline",
            GREEN,
        )

    return (
        f"+{money(abs(variance))} forecast overrun "
        "against approved cost baseline",
        RED,
    )


def render_financial(ctx, text, rect):
    v = financial_values(ctx)

    width = 612
    parts = [
        text(24, 30, "Approved funding envelope",
             17, SLATE, 600),
        text(24, 68, money(v["funding"]),
             34, NAVY, 700),
        text(636, 68, "CAD",
             15, SLATE, 600, "end"),
    ]

    scale = max(v["funding"], v["required"])
    components = [
        ("Actual modeled cost", v["actual"], GREEN),
        ("Remaining forecast cost", v["remaining"], BLUE),
        (
            "Approved contingency reserve"
            if v["utilized"] == 0
            else "Available contingency reserve",
            v["available_reserve"],
            LIGHT_SLATE,
        ),
    ]

    parts.append(
        rect(24, 90, width, 24, TRACK, "none", 4)
    )

    x = 24

    for label, value, color in components:
        segment = float(value / scale * width)

        if segment > 0:
            parts.append(
                rect(x, 90, segment, 24,
                     color, "none", 0)
            )

        x += segment

    # Preserve full calculation precision while assessing
    # funding shortfalls at the currency's cent precision.
    funding_balance = v["headroom"].quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    displayed_headroom = v["headroom"].quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )

    if displayed_headroom > 0:
        components.append(
            ("Unallocated funding headroom",
             v["headroom"], TRACK)
        )

    if funding_balance < 0:
        funding_x = 24 + float(
            v["funding"] / scale * width
        )

        parts.append(
            rect(funding_x, 86, 2, 32,
                 RED, RED, 0)
        )

    y = 146

    for label, value, color in components:
        parts.extend([
            rect(24, y - 12, 12, 12,
                 color, "none", 2),
            text(46, y, label, 16, NAVY),
            text(636, y, money(value),
                 18, NAVY, 600, "end"),
        ])

        y += 32

    if funding_balance < 0:
        parts.append(
            text(
                24, y,
                "Funding shortfall: "
                + (
                    "less than $1"
                    if abs(v["headroom"]) < Decimal("1")
                    else money(abs(v["headroom"]))
                ),
                16, RED, 700,
            )
        )

        y += 32

    parts.append(
        rect(24, y, width, 1,
             TRACK, "none", 0)
    )

    y += 36

    cost_scale = max(v["baseline"], v["forecast"])

    for label, value, color in (
        ("Approved cost baseline", v["baseline"], SLATE),
        ("Forecast modeled cost", v["forecast"], BLUE),
    ):
        parts.extend([
            text(24, y, label, 17, NAVY, 600),
            text(636, y, money(value),
                 21, NAVY, 700, "end"),
            rect(24, y + 14, width, 18,
                 TRACK, "none", 4),
        ])

        if value > 0:
            parts.append(
                rect(
                    24, y + 14,
                    float(value / cost_scale * width),
                    18, color, "none", 4,
                )
            )

        y += 76

    label, color = variance_label(
        v["baseline"], v["forecast"]
    )

    parts.append(
        text(24, y - 22, label, 15, color, 600)
    )

    y += 6

    parts.append(
        rect(24, y, width, 1, TRACK, "none", 0)
    )

    y += 36

    ratio = (
        v["utilized"] / v["reserve"]
        if v["reserve"] > 0
        else Decimal("0")
    )

    parts.extend([
        text(24, y, "Contingency reserve utilized",
             17, NAVY, 600),
        text(
            636, y,
            f"{money(v['utilized'])} "
            f"({percentage(ratio * 100)})",
            21, NAVY, 700, "end",
        ),
        rect(24, y + 14, width, 12,
             TRACK, "none", 4),
    ])

    if ratio > 0:
        parts.append(
            rect(24, y + 14,
                 float(ratio * width), 12,
                 SLATE, "none", 4)
        )

    parts.append(
        text(
            24, y + 52,
            "All amounts are modeled program costs in CAD.",
            13, SLATE,
        )
    )

    return parts, y + 70
