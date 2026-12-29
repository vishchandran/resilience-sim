"""Baseline V2 release allocation and executive roadmap."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

COMPLETE = {"complete", "completed", "approved", "validated"}

COLORS = {
    "Complete": "#15803D",
    "In progress": "#315F9B",
    "Planned": "#94A3B8",
    "At risk": "#B45309",
    "Blocked": "#B91C1C",
}

MAPPINGS = {
    "R1": (
        "WBS-027.04",
        "R1-DOC-138",
        "R1-DOC-142",
        "R1-G3",
        "WBS-034.01",
        "WBS-035.02",
    ),
    "R2": (
        "WBS-022.01",
        "R2-DOC-253",
        "R2-DOC-257",
        "R2-G3",
        "WBS-034.01-R2",
        "WBS-035.02-R2",
    ),
    "R3": (
        "WBS-026.04",
        "R3-DOC-368",
        "R3-DOC-372",
        "R3-G3",
        "WBS-034.01-R3",
        "WBS-035.02-R3",
    ),
}

LABELS = (
    ("Engineering", "Complete"),
    ("SIT", "Sign-off"),
    ("Release Evidence", "Sign-off"),
    ("G3", "Authorization"),
    ("Production", "Deployment"),
    ("Release", "Exit"),
)

SCOPES = {
    "R1": "GMT + Foundational Resilience",
    "R2": "Wire + Distributed Resilience",
    "R3": "Enterprise + Cyber Resilience",
}


def release_membership(gov, wbs):
    path = Path(gov) / (
        "baselines/v2/Baseline-V2-WBS-monthly-releases.csv"
    )

    with path.open(newline="", encoding="utf-8-sig") as f:
        source = list(csv.DictReader(f))

    allocation = {
        r["WBS ID"]: r["WS/Rlse"].strip().split("/")[-1]
        for r in source
    }

    lookup = {r["id"]: r for r in wbs}

    if len(allocation) != len(source):
        raise ValueError("Duplicate baseline activity ID")

    if len(lookup) != len(wbs):
        raise ValueError("Duplicate live WBS activity ID")

    if set(allocation) != set(lookup):
        raise ValueError("Baseline and live WBS IDs differ")

    parents = {
        r["parent_id"] for r in wbs if r["parent_id"]
    }

    groups = {r: [] for r in MAPPINGS}
    closure = []

    for r in wbs:
        if r["id"] in parents:
            continue

        release = allocation[r["id"]]

        if release in groups:
            groups[release].append(r)
        elif r["id"] == "LIFE-G4" and not release:
            closure.append(r)
        else:
            raise ValueError(
                f"Unrecognized allocation: {r['id']} {release}"
            )

    if len(closure) != 1:
        raise ValueError("G4 closure gate allocation missing")

    return groups


def effort(rows):
    baseline = sum(
        Decimal(r["baseline_hours"] or "0")
        for r in rows
    )

    earned = sum(
        Decimal(r["baseline_hours"] or "0")
        * Decimal(r["completion_pct"] or "0") / 100
        for r in rows
    )

    return baseline, earned


def completed(row, asof=None):
    """Require completion status and valid actual evidence."""

    status = row["status"].strip().lower()
    actual_end = row.get("actual_end")

    if status not in COMPLETE or not actual_end:
        return False

    finish = date.fromisoformat(actual_end)

    if asof is not None and finish > asof:
        return False

    actual_start = row.get("actual_start")

    if actual_start and date.fromisoformat(actual_start) > finish:
        raise ValueError("Actual completion precedes actual start")

    return True


def held(row):
    status = row["status"].strip().lower()

    return (
        status in {"blocked", "hold", "on hold"}
        or (
            status not in COMPLETE
            and "HOLD:" in row.get("schedule_note", "")
        )
    )


def milestone_status(row, asof):
    status = row["status"].strip().lower()

    if completed(row, asof):
        return "Complete"

    if row["status"].strip().lower() in COMPLETE:
        return "Blocked"

    if held(row):
        return "Blocked"

    if (
        status in {"at risk", "delayed"}
        or row["forecast_end"] > row["baseline_end"]
        or row["baseline_end"] < asof.isoformat()
    ):
        return "At risk"

    if (
        status in {"in progress", "active", "started"}
        or row.get("actual_start")
    ):
        return "In progress"

    return "Planned"


def engineering_scope(members, boundary):
    """Select engineering packages independently of schedule dates."""

    scope = []

    for row in members:
        activity_id = row["id"]

        if row["phase"].strip().lower() != "execution":
            continue

        if not activity_id.startswith("WBS-"):
            continue

        package = activity_id.split(".")[0].split("-")[1]

        if package.isdigit() and 1 <= int(package) <= 27:
            scope.append(row)

    if boundary["id"] not in {r["id"] for r in scope}:
        raise ValueError("Engineering boundary missing from scope")

    return scope


def engineering_milestone(members, boundary, asof):
    scope = engineering_scope(members, boundary)

    result = dict(boundary)
    result["actual_end"] = ""

    if all(completed(r, asof) for r in scope):
        result["status"] = "Complete"
        result["actual_end"] = max(
            r["actual_end"] for r in scope
        )
    elif any(
        milestone_status(r, asof) == "Blocked"
        for r in scope
    ):
        result["status"] = "Blocked"
    elif any(
        milestone_status(r, asof) == "At risk"
        for r in scope
    ):
        result["status"] = "At risk"
    elif any(
        completed(r, asof)
        or (
            r.get("actual_start")
            and date.fromisoformat(r["actual_start"]) <= asof
        )
        or r["status"].strip().lower() in {
            "in progress", "active", "started"
        }
        for r in scope
    ):
        result["status"] = "In progress"
    else:
        result["status"] = "Planned"

    result["forecast_end"] = max(
        r.get("forecast_end") or r["baseline_end"]
        for r in scope
    )

    return result


def authorized_milestone(row, gates, gate_id, asof):
    """Require formal authorization and evidenced WBS completion."""

    result = dict(row)

    records = [
        g for g in gates
        if g["gate"] == gate_id
        and g["record_type"] == "Authorization"
    ]

    if len(records) != 1:
        raise ValueError(
            f"Expected one authorization record: {gate_id}"
        )

    auth = records[0]
    approval = auth.get("approval_date")

    approved = (
        auth["status"].strip().lower() == "approved"
        and bool(approval)
        and date.fromisoformat(approval) <= asof
    )

    if approved and completed(row, asof):
        result["actual_end"] = max(
            row["actual_end"], approval
        )
    else:
        result["actual_end"] = ""

        if (
            result["status"].strip().lower() in COMPLETE
            or auth["status"].strip().lower()
            in {"rejected", "blocked", "hold", "withdrawn"}
        ):
            result["status"] = "Blocked"

    return result


def display_date(value):
    return date.fromisoformat(value).strftime("%d %b")


def selected_date(row):
    """Select the displayed date without changing source records."""

    if completed(row):
        return row["actual_end"]

    return row["forecast_end"] or row["baseline_end"]


def render_roadmap(ctx, text, rect):
    gov = ctx["GOV"]
    data = ctx["data"]
    wbs = data["wbs"]
    asof = ctx["asof"]

    groups = release_membership(gov, wbs)
    lookup = {r["id"]: r for r in wbs}
    gates = data["stage-gates"]

    parts = []

    for i, (release, ids) in enumerate(MAPPINGS.items()):
        y = 8 + i * 148
        members = groups[release]
        baseline, earned = effort(members)

        if baseline <= 0:
            raise ValueError(
                f"Zero release baseline: {release}"
            )

        pct = earned / baseline * 100

        parts += [
            rect(8, y, 884, 138,
                 "#F8FAFC", "#CBD5E1", 8),
            text(24, y + 27, f"Release {release[1:]}",
                 19, "#18344E", 700),
            text(24, y + 48, SCOPES[release],
                 14, "#64748B"),
            text(872, y + 37, f"{pct:.0f}%",
                 30, "#15803D" if pct == 100
                 else "#315F9B" if earned
                 else "#64748B",
                 700, "end"),
            rect(82, y + 73, 735, 2,
                 "#CBD5E1", "#CBD5E1", 0),
        ]

        for j, (id, labels) in enumerate(
            zip(ids, LABELS)
        ):
            x = 82 + j * 147
            row = lookup[id]

            if j == 0:
                row = engineering_milestone(
                    members, row, asof
                )
            elif j == 3:
                row = authorized_milestone(
                    row, gates, id
                , asof)

            status = milestone_status(row, asof)
            color = COLORS[status]

            parts += [
                f'<circle cx="{x}" cy="{y+74}" r="7" '
                f'fill="{color}" stroke="#F8FAFC" '
                f'stroke-width="2"/>',
                text(x, y + 96, labels[0],
                     13, "#18344E", 600, "middle"),
                text(x, y + 111, labels[1],
                     13, "#18344E", 600, "middle"),
                text(x, y + 130,
                     display_date(selected_date(row)),
                     14, "#475569", 600, "middle"),
            ]

    closure = authorized_milestone(
        lookup["LIFE-G4"], gates, "G4"
    , asof)

    status = milestone_status(closure, asof)
    y = 452

    parts += [
        rect(8, y, 884, 60,
             "#F1F5F9", "#CBD5E1", 8),
        text(24, y + 36, "G4 — Project Closure",
             17, "#18344E", 700),
        text(450, y + 36, status,
             14, COLORS[status], 600, "middle"),
        text(872, y + 36,
             date.fromisoformat(
                 selected_date(closure)
             ).strftime("%d %b %Y"),
             16, "#18344E", 600, "end"),
    ]

    for i, (status, color) in enumerate(
        COLORS.items()
    ):
        x = 30 + i * 174

        parts += [
            f'<circle cx="{x}" cy="535" r="5" '
            f'fill="{color}"/>',
            text(x + 12, 540, status,
                 13, "#475569"),
        ]

    return parts
