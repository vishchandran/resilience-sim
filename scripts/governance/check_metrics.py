"""Validate executive metrics against authoritative registers."""

from pathlib import Path
import csv
import json
from defusedxml import ElementTree as ET

gov = Path("docs/00-program-governance")
registers = gov / "registers"

def load(name):
    with (registers / name).open(newline="") as f:
        return list(csv.DictReader(f))

def num(row, key):
    return float(row.get(key) or 0)

def values(name):
    return [
        "".join(e.itertext())
        for e in ET.parse(gov / "assets" / name).iter()
        if e.tag.split("}")[-1] == "text"
    ]

def check_card(name, label, expected):
    displayed = values(name)

    assert displayed.count(label) == 1, (
        f"{name}: Missing or duplicate label: {label}"
    )

    index = displayed.index(label)
    actual = displayed[index + 1]

    assert actual == expected, (
        f"{name}: {label}: expected {expected}, got {actual}"
    )

    print(f"PASS: {label} = {expected}")

def signed(v):
    return f"{v:+,.2f}".rstrip("0").rstrip(".") + "h"

def money(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"

program = json.loads(
    (registers / "program.json").read_text()
)

wbs = load("wbs.csv")
tasks = load("daily-tasks.csv")

parents = {
    r["parent_id"] for r in wbs if r["parent_id"]
}

leaves = [
    r for r in wbs if r["id"] not in parents
]

baseline = sum(
    num(r, "baseline_hours") for r in leaves
)

assert baseline > 0

earned = sum(
    num(r, "baseline_hours")
    * num(r, "completion_pct") / 100
    for r in leaves
)

assert all(
    r["date"] <= program["reporting_date"] for r in tasks
), "Daily actuals exceed reporting cutoff"

actual = sum(
    num(r, "actual_hours") for r in tasks
)

remaining_wbs = sum(
    num(r, "remaining_hours") for r in leaves
)

remaining_non_wbs = sum(
    num(r, "remaining_hours")
    for r in tasks
    if not r["wbs_id"].strip()
    and r["status"] != "Complete"
)

remaining = remaining_wbs + remaining_non_wbs
forecast = actual + remaining

effort = "exec-effort.svg"

for label, expected in [
    ("Approved baseline", f"{baseline:g}h"),
    ("Actual effort", f"{actual:g}h"),
    ("Remaining WBS effort", f"{remaining_wbs:g}h"),
    ("Remaining non-WBS effort", f"{remaining_non_wbs:g}h"),
    ("Remaining effort", f"{remaining:g}h"),
    ("Forecast total", f"{forecast:g}h"),
    ("Net earned variance", signed(earned-actual)),
    ("Forecast effort variance", signed(forecast-baseline))
]:
    check_card(effort, label, expected)

summary = "exec-summary.svg"

check_card(
    summary,
    "Overall health",
    program["overall_rag"]
)

check_card(
    summary,
    "Earned completion",
    f"{earned/baseline:.2%}"
)

check_card(
    summary,
    "Net earned effort variance",
    signed(earned-actual)
)

financial = load("financial-baseline.csv")

base_cost = sum(
    num(r, "amount")
    for r in financial
    if r["id"] in ("FIN-1", "FIN-2", "FIN-3")
)

if program.get("baseline_version") == "V2":
    from decimal import Decimal

    historical = program["calculation_policy"][
        "historical_financial_basis"
    ]

    historical_hours = Decimal(
        str(historical["baseline_effort_hours"])
    )
    historical_budget = Decimal(
        historical["modeled_base_budget"]
    )

    assert historical_hours == Decimal("581")
    assert historical_budget == Decimal("233000")
    assert Decimal(str(base_cost)) == historical_budget

    rate = float(historical_budget / historical_hours)

    approved = program["approved_v2_financial_baseline"]

    projection = {
        row["id"]: row
        for row in load("financial-projection.csv")
    }

    approved_envelope = Decimal(
        approved["approved_funding_envelope"]
    )
    approved_reserve = Decimal(
        approved["contingency_reserve"]
    )
    approval_forecast = Decimal(
        approved["forecast_base_cost_at_approval"]
    )

    assert approved_envelope == (
        approval_forecast + approved_reserve
    )

    assert approved_reserve == (
        approval_forecast * Decimal("0.20")
    ).quantize(Decimal("0.01"))

    assert projection["PROJ-V2-016"]["status"] == "Approved"

    assert Decimal(
        projection["PROJ-V2-016"]["value"]
    ) == approved_envelope

    assert Decimal(
        projection["PROJ-V2-015"]["value"]
    ) == approved_reserve

    assert program["funding_approval_status"] == "Approved"

    base_cost = float(
        approved["baseline_delivery_cost"]
    )

    expected_baseline_cost = (
        Decimal(str(baseline))
        * historical_budget / historical_hours
    ).quantize(Decimal("0.01"))

    assert Decimal(str(base_cost)) == expected_baseline_cost

else:
    rate = base_cost / baseline
forecast_cost = forecast * rate
forecast_saving = base_cost - forecast_cost

check_card(
    "exec-budget.svg",
    "Forecast base cost",
    money(forecast_cost)
)

check_card(
    "exec-budget.svg",
    "Forecast saving",
    money(forecast_saving)
)

check_card(
    summary,
    "Forecast base saving",
    money(forecast_saving)
)

if program.get("baseline_version") == "V2":
    check_card(
        "exec-budget.svg",
        "Approved funding",
        money(float(approved_envelope))
    )
    check_card(
        "exec-budget.svg",
        "Modeled baseline cost",
        money(base_cost)
    )
    print("PASS: Approved V2 funding independently reconciled")

print("\nPASS: Executive metrics reconcile to source registers")
print(f"Baseline: {baseline:g}h")
print(f"Actual: {actual:g}h")
print(f"Earned: {earned:g}h")
print(f"Remaining WBS: {remaining_wbs:g}h")
print(f"Remaining non-WBS: {remaining_non_wbs:g}h")
print(f"Forecast: {forecast:g}h")
print(f"Net earned variance: {signed(earned-actual)}")
print(f"Forecast variance: {signed(forecast-baseline)}")
print(f"Forecast base cost: {money(forecast_cost)}")
print(f"Forecast base saving: {money(forecast_saving)}")
print(f"Overall health: {program['overall_rag']}")
