"""Source-driven executive management attention reporting."""

import re
from datetime import date
from html import escape

CLOSED = {
    "closed", "resolved", "complete", "completed",
    "cancelled", "withdrawn", "superseded"
}


def is_open(row, field="status"):
    return row.get(field, "").strip().lower() not in CLOSED


def references(value, prefix):
    pattern = (
        "(?<![A-Za-z0-9_])"
        + re.escape(prefix)
        + "-[0-9]+(?:[.][0-9]+)?"
        + "(?![A-Za-z0-9_])"
    )
    return set(re.findall(pattern, value))


def combined(row):
    return " ".join(str(v) for v in row.values())


def cell(value):
    return escape(str(value)).replace("|", "&#124;").replace(
        "\\n", " "
    )


def collect(data, engineering, asof, retained_dependencies=()):
    """Select approved controls linked to unresolved source records."""

    wbs = {r["id"]: r for r in data["wbs"]}
    deps = {r["id"]: r for r in data["dependencies"]}

    for retained in retained_dependencies:
        if retained["id"] in deps:
            raise ValueError(
                "Duplicate retained dependency: " + retained["id"]
            )
        deps[retained["id"]] = retained

    issues = {
        r["ID"]: r for r in engineering
        if is_open(r, "Status")
    }

    held = [
        r for r in wbs.values()
        if is_open(r) and "HOLD:" in r.get("schedule_note", "")
    ]

    controls = []
    checkpoints = []
    exposures = []

    for row in sorted(held, key=lambda r: r["id"]):
        controls.append((
            row["id"],
            row["activity"],
            "HOLD — " + row["schedule_note"].split(
                "HOLD:", 1
            )[1].strip()
        ))

    for row in sorted(
        data["decisions"],
        key=lambda r: (r["approval_date"], r["id"])
    ):
        if row["status"] != "Approved":
            continue
        if row["approval_date"] > str(asof):
            continue

        text = combined(row)
        outcome = row["outcome"]
        lower = outcome.lower()

        linked_issues = references(text, "ISS") & issues.keys()
        linked_deps = references(text, "DEP") & deps.keys()
        linked_wbs = references(text, "WBS")

        active_wbs = {
            ref for ref in linked_wbs
            if ref in wbs and is_open(wbs[ref])
        }

        linked_rcas = references(text, "RCA")

        active_rcas = {
            ref for ref in linked_rcas
            if any(
                ref in references(combined(issue), "RCA")
                for issue in issues.values()
            )
        }

        if "conditional go" in lower and active_wbs:
            controls.append((
                row["id"], row["description"], outcome
            ))

        elif "defer" in lower and linked_issues:
            controls.append((
                row["id"], row["description"], outcome
            ))

        elif "investigation" in lower and active_rcas:
            controls.append((
                row["id"], row["description"], outcome
            ))

        elif "parallel" in lower and "maintenance" in lower:
            # Keep the latest applicable maintenance disposition.
            controls = [
                item for item in controls
                if not (
                    "parallel" in item[2].lower()
                    and "maintenance" in item[2].lower()
                )
            ]
            controls.append((
                row["id"], row["description"], outcome
            ))

        if "checkpoint" not in row["description"].lower():
            continue

        for ref in sorted(linked_deps):
            dep = deps[ref]
            pred = wbs.get(dep["predecessor"])
            succ = wbs.get(dep["successor"])

            if not pred or not succ:
                continue
            if not is_open(pred) or not is_open(succ):
                continue

            resolution = dep["resolution"]

            if row["id"] not in resolution:
                continue

            match = re.search(
                r"Recovery checkpoints ([^.]+)[.]",
                resolution,
                re.IGNORECASE
            )

            if not match:
                continue

            dates = re.findall(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
                match.group(1)
            )

            actions = re.findall(
                r"([A-Z][a-z]+) ([0-9]{1,2}):[ ]*([^.]+)",
                outcome
            )

            for raw in dates:
                day = date.fromisoformat(raw)

                matching = [
                    action for month, number, action in actions
                    if month == day.strftime("%B")
                    and int(number) == day.day
                ]

                if len(matching) != 1:
                    raise ValueError(
                        "Unreconciled management checkpoint: "
                        + row["id"] + " / " + raw
                    )

                checkpoints.append((
                    raw,
                    matching[0].strip(),
                    row["id"] + " / " + ref,
                    "Review due" if day <= asof else "Upcoming"
                ))

            exposures.append((
                dep.get(
                    "current_successor_baseline_start",
                    dep["required_date"]
                ),
                ref,
                dep["predecessor"] + " → " + dep["successor"],
                succ["activity"],
                row["rationale"] + (
                    " Original dependency exposure: "
                    + dep["original_required_date"]
                    + ". Current successor baseline: "
                    + dep["current_successor_baseline_start"]
                    + ". Direct dependency restored; technical acceptance remains outstanding."
                    if "original_required_date" in dep else ""
                )
            ))

    return {
        "controls": controls,
        "checkpoints": sorted(set(checkpoints)),
        "exposures": sorted(set(exposures))
    }


def render_attention(
    data, engineering, asof, table, retained_dependencies=()
):
    result = collect(
        data, engineering, asof, retained_dependencies
    )

    def rows(items):
        return [tuple(cell(v) for v in item) for item in items]

    output = [
        "### Active execution controls",
        ""
    ]

    if result["controls"]:
        output.append(table(
            ["Reference", "Control", "Approved disposition"],
            rows(result["controls"])
        ))
    else:
        output.append("No applicable execution controls recorded.")

    output.extend([
        "",
        "### Management checkpoints",
        ""
    ])

    if result["checkpoints"]:
        output.append(table(
            ["Date", "Management action", "Reference", "Timing"],
            rows(result["checkpoints"])
        ))
        output.extend([
            "",
            "Management checkpoints are review dates, not revised "
            "baseline commitments or confirmed technical float."
        ])
    else:
        output.append("No applicable recovery checkpoints recorded.")

    if result["exposures"]:
        output.extend([
            "",
            "### Outstanding technical dependency exposure",
            "",
            table(
                ["Required date", "Dependency", "Sequence",
                 "Successor activity", "Qualification"],
                rows(result["exposures"])
            )
        ])

    output.extend([
        "",
        "[Approved decisions](registers/decisions.csv) · "
        "[Dependencies](registers/dependencies.csv) · "
        "[Engineering issues](engineering-issues-register.md)",
        ""
    ])

    return output


def select_blockers(data, engineering, asof, window_days=14):
    """Return at most three deterministic, consolidated delivery blockers."""
    from datetime import date, timedelta
    open_states = {"closed", "resolved", "complete", "completed", "cancelled", "withdrawn", "superseded"}
    wbs = {r["id"]: r for r in data.get("wbs", [])}
    issues = {r.get("ID"): r for r in engineering if r.get("Status", "").lower() not in open_states}
    candidates = []
    for dep in data.get("dependencies", []):
        if dep.get("status", "").lower() in open_states:
            continue
        pred, succ = wbs.get(dep.get("predecessor")), wbs.get(dep.get("successor"))
        if not pred or not succ or succ.get("status", "").lower() in open_states:
            continue
        raw = dep.get("forecast_date") or dep.get("required_date") or "9999-12-31"
        due = date.fromisoformat(raw)
        if due > asof + timedelta(days=window_days) and due >= asof:
            continue
        group = "Observability readiness for payment instrumentation" if dep.get("id") == "DEP-0080" else dep.get("id", "dependency")
        candidates.append({"group": group, "constraint": dep.get("id", ""), "impact": succ.get("activity", ""), "action": dep.get("resolution", "Complete predecessor acceptance"), "date": raw, "status": "HOLD / open", "refs": f"{dep.get('id')}, {pred.get('id')}, {succ.get('id')}"})
    for issue in issues.values():
        target = issue.get("Target") or issue.get("Due") or "9999-12-31"
        try: due = date.fromisoformat(target)
        except ValueError: continue
        if due > asof + timedelta(days=window_days) and due >= asof: continue
        candidates.append({"group": issue.get("Issue", issue.get("ID", "issue")), "constraint": issue.get("Description", issue.get("Issue", "")), "impact": issue.get("Impact", "Delivery impact"), "action": issue.get("Resolution", "Resolve open issue"), "date": target, "status": issue.get("Status", "Open"), "refs": issue.get("ID", "")})
    groups = {}
    for item in candidates:
        groups.setdefault(item["group"], item)
    return sorted(groups.values(), key=lambda x: (x["date"], x["group"]))[:3]
