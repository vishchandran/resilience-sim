"""Reconcile compact executive metrics to authoritative registers."""

if not __debug__:
    raise RuntimeError(
        "Metric validation requires Python assertions enabled"
    )

from pathlib import Path
import csv, json, re
from decimal import Decimal, ROUND_HALF_UP
from defusedxml import ElementTree as ET

gov = Path("docs/00-program-governance")
reg = gov / "registers"
program = json.loads((reg / "program.json").read_text())
def rows(name):
    with (reg / name).open(newline="") as f: return list(csv.DictReader(f))
wbs = rows("wbs.csv")
parents = {r["parent_id"] for r in wbs if r["parent_id"]}
leaves = [r for r in wbs if r["id"] not in parents]
def number(value):
    return Decimal(value or "0")


def half_hour(value):
    return (
        (value * 2).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        ) / 2
    )


def formatted_hours(value):
    return f"{half_hour(value):,.1f}h"


def svg_labels(filename):
    return [
        "".join(e.itertext()).strip()
        for e in ET.parse(gov / "assets" / filename).iter()
        if e.tag.split("}")[-1] == "text"
    ]


baseline = sum(
    number(r["baseline_hours"]) for r in leaves
)

earned = sum(
    number(r["baseline_hours"])
    * number(r["completion_pct"]) / 100
    for r in leaves
)

tasks = rows("daily-tasks.csv")

actual = sum(
    number(r["actual_hours"]) for r in tasks
)

remaining = (
    sum(number(r["remaining_hours"]) for r in leaves)
    + sum(
        number(r["remaining_hours"])
        for r in tasks
        if not r["wbs_id"].strip()
        and r["status"] != "Complete"
    )
)

forecast = actual + remaining

assert baseline > 0, "Invalid approved baseline"
assert actual >= 0, "Negative actual effort"
assert remaining >= 0, "Negative remaining effort"
assert 0 <= earned <= baseline, "Invalid earned effort"

assert len({r["id"] for r in wbs}) == len(wbs)
assert len(leaves) + len(parents) == len(wbs)

# Retain independent reconciliation to the approved
# V2 baseline source rather than a checkpoint constant.
source_path = (
    gov / "baselines/v2/"
    "Baseline-V2-WBS-monthly-releases.csv"
)

with source_path.open(
    newline="", encoding="utf-8-sig"
) as f:
    source = list(csv.DictReader(f))

source_ids = {r["WBS ID"] for r in source}
live_ids = {r["id"] for r in wbs}

assert len(source_ids) == len(source)
assert source_ids == live_ids, "Baseline WBS IDs differ"

source_baseline = sum(
    number(r["Planned Effort (h)"])
    for r in source
    if r["WBS ID"] not in parents
)

assert baseline == source_baseline, (
    f"Approved baseline mismatch: "
    f"{baseline} != {source_baseline}"
)

print("PASS: V2 baseline and leaf-row reconciliation")

variance = baseline - forecast
displayed_variance = half_hour(abs(variance))

if displayed_variance == 0:
    variance_text = (
        "Forecast aligned with approved baseline"
    )
elif variance > 0:
    variance_text = (
        f"+{displayed_variance:,.1f}h forecast saving "
        "against approved baseline"
    )
else:
    variance_text = (
        f"+{displayed_variance:,.1f}h forecast overrun "
        "against approved baseline"
    )

expected = [
    "Approved baseline",
    formatted_hours(baseline),
    "Forecast effort",
    formatted_hours(forecast),
    variance_text,
    "Actual effort consumed",
    formatted_hours(actual),
    "Remaining effort",
    formatted_hours(remaining),
]

actual_labels = svg_labels("exec-effort.svg")

assert actual_labels == expected, (
    f"Effort presentation mismatch:\n"
    f"Expected: {expected}\n"
    f"Actual: {actual_labels}"
)

print("PASS: Four effort measures and presentation rounding")
print("PASS: Dynamic forecast variance reconciliation")

summary_labels = svg_labels("exec-summary.svg")

rag = program["overall_rag"]

assert rag in {"GREEN", "AMBER", "RED"}

for label, expected_value in (
    ("Overall health", rag),
    (
        "Earned completion",
        f"{round(earned / baseline * 100):.0f}%",
    ),
    (
        "Actual effort consumed",
        f"{round(actual / baseline * 100):.0f}%",
    ),
):
    assert summary_labels.count(label) == 1, label

    index = summary_labels.index(label)

    assert summary_labels[index + 1] == expected_value, (
        f"{label}: expected {expected_value}, "
        f"found {summary_labels[index + 1]}"
    )

print("PASS: Authorized health and executive metric integrity")
print("PASS: Dynamic metrics validation")


# Independent financial assurance
from datetime import date

cutoff = date.fromisoformat(program["reporting_date"])

assert len({r["id"] for r in tasks}) == len(tasks)

for row in tasks:
    assert date.fromisoformat(row["date"]) <= cutoff, (
        "Actual effort exceeds reporting cutoff",
        row["id"],
    )
    assert number(row["actual_hours"]) >= 0, row["id"]
    assert number(row["remaining_hours"]) >= 0, row["id"]

print("PASS: Daily task uniqueness and reporting cutoff")

source_by_id = {r["WBS ID"]: r for r in source}

for row in wbs:
    approved_row = source_by_id[row["id"]]

    if row["id"] not in parents:
        assert number(row["baseline_hours"]) == number(
            approved_row["Planned Effort (h)"]
        ), f"Activity baseline mismatch: {row['id']}"

    assert row["baseline_start"] == approved_row[
        "Planned Start"
    ], row["id"]

    assert row["baseline_end"] == approved_row[
        "Planned End"
    ], row["id"]

    assert number(row["remaining_hours"]) >= 0, row["id"]

    assert 0 <= number(row["completion_pct"]) <= 100, (
        row["id"]
    )

# Parent rollups reconcile to detailed descendants.
from collections import defaultdict

children = defaultdict(list)

for row in wbs:
    if row["parent_id"]:
        children[row["parent_id"]].append(row)

wbs_by_id = {r["id"]: r for r in wbs}


def descendant_leaves(parent_id, ancestry=()):
    assert parent_id not in ancestry, (
        "Cyclic WBS hierarchy", parent_id
    )

    result = []

    for child in children[parent_id]:
        if child["id"] in parents:
            result.extend(
                descendant_leaves(
                    child["id"], ancestry + (parent_id,)
                )
            )
        else:
            result.append(child)

    return result


for parent_id in sorted(parents):
    descendants = descendant_leaves(parent_id)

    assert descendants, parent_id

    canonical_total = sum(
        number(r["baseline_hours"])
        for r in descendants
    )

    approved_total = sum(
        number(
            source_by_id[r["id"]]["Planned Effort (h)"]
        )
        for r in descendants
    )

    assert canonical_total == approved_total, parent_id

    assert number(
        wbs_by_id[parent_id]["baseline_hours"]
    ) == canonical_total, (
        "Parent rollup mismatch", parent_id
    )

print("PASS: Detailed activity baseline and date reconciliation")
print(f"PASS: {len(parents)} parent rollups reconcile to descendants")


def cents(value):
    return value.quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def dollars(value):
    return f"${value.quantize(Decimal('1'), rounding=ROUND_HALF_UP):,.0f}"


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

financial = rows("financial-baseline.csv")
financial_by_id = {r["id"]: r for r in financial}

assert len(financial_by_id) == len(financial)

assert sum(
    number(financial_by_id[key]["amount"])
    for key in ("FIN-1", "FIN-2", "FIN-3")
) == historical_budget

rate = historical_budget / historical_hours

approved = program["approved_v2_financial_baseline"]

assert approved["currency"] == "CAD"
assert approved["modeled_only"] is True
assert program["funding_approval_status"] == "Approved"

funding = Decimal(approved["approved_funding_envelope"])
reserve = Decimal(approved["contingency_reserve"])
approval_forecast = Decimal(
    approved["forecast_base_cost_at_approval"]
)
baseline_cost = Decimal(approved["baseline_delivery_cost"])

assert funding == approval_forecast + reserve
assert reserve == cents(approval_forecast * Decimal("0.20"))
assert baseline_cost == cents(baseline * rate)

projection_rows = rows("financial-projection.csv")
projection = {r["id"]: r for r in projection_rows}

assert len(projection) == len(projection_rows)

for key, expected_value in (
    ("PROJ-V2-004", historical_budget),
    ("PROJ-V2-005", baseline_cost),
    ("PROJ-V2-012", approval_forecast),
    ("PROJ-V2-015", reserve),
    ("PROJ-V2-016", funding),
):
    assert number(projection[key]["value"]) == expected_value, key

for key in ("PROJ-V2-015", "PROJ-V2-016"):
    assert projection[key]["status"] == "Approved"

print("PASS: Historical modeled rate")
print("PASS: Approved V2 cost baseline")
print("PASS: Fixed approved funding and contingency")
print("PASS: Financial projection reconciliation")

cost_rows = rows("cost-tracker.csv")
cost_by_id = {r["id"]: r for r in cost_rows}

assert len(cost_by_id) == len(cost_rows)

cost_bearing_tasks = [
    row for row in tasks
    if number(row["actual_hours"]) > 0
]

assert set(cost_by_id) == {
    "COST-" + row["id"] for row in cost_bearing_tasks
}, "Cost tracker and positive-actual task coverage differ"

for task in cost_bearing_tasks:
    cost = cost_by_id["COST-" + task["id"]]

    assert cost["date"] == task["date"]
    assert cost["wbs_id"] == task["wbs_id"]
    assert cost["evidence_ref"] == task["evidence_ref"]

    expected_cost = number(task["actual_hours"]) * rate

    assert abs(
        number(cost["modeled_base_cost"]) - expected_cost
    ) < Decimal("0.000001"), task["id"]

actual_cost = sum(
    number(r["modeled_base_cost"]) for r in cost_rows
)

assert cents(actual_cost) == cents(actual * rate)

forecast_cost = forecast * rate
remaining_cost = forecast_cost - actual_cost

assert remaining_cost >= 0

assert cents(remaining_cost) == cents(remaining * rate)

print("PASS: Daily task to modeled cost reconciliation")
print("PASS: Actual, remaining and forecast cost reconciliation")

# Validate approved presentation against independent calculations.
budget_labels = svg_labels("exec-budget.svg")


def check_financial_label(label, expected_value):
    assert budget_labels.count(label) == 1, label

    index = budget_labels.index(label)

    assert budget_labels[index + 1] == expected_value, (
        label,
        expected_value,
        budget_labels[index + 1],
    )


for label, value in (
    ("Approved funding envelope", funding),
    ("Actual modeled cost", actual_cost),
    ("Remaining forecast cost", remaining_cost),
    ("Approved cost baseline", baseline_cost),
    ("Forecast modeled cost", forecast_cost),
):
    check_financial_label(label, dollars(value))

saving = baseline_cost - forecast_cost

rounded_saving = abs(saving).quantize(
    Decimal("1"), rounding=ROUND_HALF_UP
)

if rounded_saving == 0:
    expected_variance = (
        "Forecast aligned with approved cost baseline"
    )
elif saving > 0:
    expected_variance = (
        f"+{dollars(saving)} forecast saving "
        "against approved cost baseline"
    )
else:
    expected_variance = (
        f"+{dollars(abs(saving))} forecast overrun "
        "against approved cost baseline"
    )

assert budget_labels.count(expected_variance) == 1

# Independent contingency reconciliation.
contingency = rows("contingency.csv")

from contingency_control import validated_utilization
from datetime import date as contingency_date
import json as contingency_json

contingency_program = contingency_json.loads(
    Path(
        "docs/00-program-governance/registers/program.json"
    ).read_text()
)

contingency_asof = contingency_date.fromisoformat(
    contingency_program["reporting_date"]
)

validated_utilization(contingency, contingency_asof)

assert len({r["id"] for r in contingency}) == len(contingency)

approved_draws = [
    r for r in contingency
    if r["status"] == "Approved"
]

for draw in approved_draws:
    assert date.fromisoformat(draw["date"]) <= cutoff
    assert number(draw["amount"]) > 0
    assert draw["approval_ref"].strip()

utilized = sum(
    (number(r["amount"]) for r in approved_draws),
    Decimal("0")
)

assert 0 <= utilized <= reserve

available_reserve = reserve - utilized

reserve_label = (
    "Approved contingency reserve"
    if utilized == 0
    else "Available contingency reserve"
)

check_financial_label(
    reserve_label,
    dollars(available_reserve),
)

utilization_pct = (
    utilized / reserve * 100
    if reserve else Decimal("0")
)

rounded_pct = utilization_pct.quantize(
    Decimal("1"), rounding=ROUND_HALF_UP
)

check_financial_label(
    "Contingency reserve utilized",
    f"{dollars(utilized)} ({rounded_pct:.0f}%)",
)

# Reconcile funding coverage under the existing model.
headroom = funding - forecast_cost - available_reserve

shortfalls = [
    label for label in budget_labels
    if label.startswith("Funding shortfall:")
]

rounded_headroom = headroom.quantize(
    Decimal("1"), rounding=ROUND_HALF_UP
)

if cents(headroom) < 0:
    expected_shortfall = (
        "Funding shortfall: "
        + (
            "less than $1"
            if abs(headroom) < Decimal("1")
            else dollars(abs(headroom))
        )
    )

    assert shortfalls == [expected_shortfall]

else:
    assert not shortfalls, shortfalls

if rounded_headroom > 0:
    check_financial_label(
        "Unallocated funding headroom",
        dollars(headroom),
    )
else:
    assert "Unallocated funding headroom" not in budget_labels

print("PASS: Approved contingency utilization")
print("PASS: Available contingency reconciliation")
print("PASS: Funding coverage presentation")

print("PASS: Independent financial presentation reconciliation")

print(f"Approved funding: {cents(funding):,.2f} CAD")
print(f"Actual modeled cost: {cents(actual_cost):,.2f} CAD")
print(f"Remaining forecast cost: {cents(remaining_cost):,.2f} CAD")
print(f"Forecast modeled cost: {cents(forecast_cost):,.2f} CAD")
print(f"Forecast saving: {cents(saving):,.2f} CAD")

print("PASS: Financial metric assurance")
