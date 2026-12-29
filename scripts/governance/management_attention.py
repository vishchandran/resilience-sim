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
    """Select material near-term blockers by causal dependency."""
    from datetime import timedelta
    from decision_authority import effective_decision

    if window_days < 0:
        raise ValueError("Negative reporting window")

    cutoff = asof + timedelta(days=window_days)
    wbs = {r["id"]: r for r in data["wbs"]}
    terminal = CLOSED | {
        "approved", "validated", "cancelled", "canceled",
        "withdrawn", "superseded", "resolved", "satisfied"
    }

    def active(row):
        return row.get("status", "").strip().lower() not in terminal

    def held(row):
        return active(row) and (
            row.get("status", "").strip().lower()
            in {"blocked", "hold", "on hold"}
            or "HOLD:" in row.get("schedule_note", "").upper()
        )

    def parse_day(raw):
        return date.fromisoformat(raw) if raw else None

    def start(row):
        return parse_day(
            row.get("forecast_start")
            or row.get("baseline_start")
        )

    def end(row):
        return parse_day(
            row.get("forecast_end")
            or row.get("baseline_end")
        )

    blocked = {
        key for key, row in wbs.items()
        if held(row)
    }

    parents = {
        r.get("parent_id") for r in wbs.values()
        if r.get("parent_id")
    }
    blocked -= parents

    formal_holds = {}

    for gate in data.get("stage-gates", []):
        if gate.get("record_type", "").strip().lower() != "authorization":
            continue

        if gate.get("status", "").strip().lower() not in {
            "blocked", "hold", "on hold", "no go", "no-go"
        }:
            continue

        key = gate.get("gate", "")
        if key == "G4":
            key = "LIFE-G4"

        approval = parse_day(gate.get("approval_date"))

        if approval and approval > asof:
            continue

        if key not in wbs or key in parents:
            continue

        if not active(wbs[key]):
            continue

        blocked.add(key)
        formal_holds.setdefault(key, []).append(gate)

    edges = []
    for dep in data.get("dependencies", []):
        if not active(dep):
            continue

        if "technical" not in dep.get("type", "").lower():
            continue

        pred = dep.get("predecessor")
        succ = dep.get("successor")

        if pred not in wbs or succ not in wbs:
            continue
        if not active(wbs[pred]) or not active(wbs[succ]):
            continue

        edges.append((pred, succ, dep))

    open_issues = [
        row for row in engineering
        if is_open(row, "Status")
        and row.get("Status", "").strip().lower()
        not in terminal
    ]

    # Explicit issue-level blocking evidence may establish
    # a blocker even before the WBS status is updated.
    for issue in open_issues:
        if issue.get("Status", "").strip().lower() not in {
            "blocked", "hold", "on hold"
        }:
            continue

        for key in references(issue.get("Target", ""), "WBS"):
            if key in wbs and key not in parents and active(wbs[key]):
                blocked.add(key)

    # Merge explicitly held activities only when a mandatory
    # technical dependency connects them.
    groups = [{key} for key in sorted(blocked)]

    for pred, succ, dep in edges:
        if pred not in blocked or succ not in blocked:
            continue

        left = next(g for g in groups if pred in g)
        right = next(g for g in groups if succ in g)

        if left is not right:
            merged = left | right
            groups.remove(left)
            groups.remove(right)
            groups.append(merged)

    decisions = data.get("decisions", [])

    approved = [
        row for row in decisions
        if effective_decision(
            decisions, row["id"], asof
        ) is not None
    ]

    candidates = []

    for group in groups:
        refs = set(group)
        impacts = {}
        dates = []
        internal_dates = []
        linked_issues = []
        linked_gates = []

        for key in sorted(group):
            for gate in formal_holds.get(key, []):
                linked_gates.append(gate)
                refs.add(gate["id"])

                due = parse_day(gate.get("due_date"))
                if due and due <= cutoff:
                    internal_dates.append(due)

        for key in group:
            due = end(wbs[key])
            if due and due <= cutoff:
                internal_dates.append(due)

        for pred, succ, dep in edges:
            if pred not in group:
                continue

            due = parse_day(
                dep.get("forecast_date")
                or dep.get("required_date")
            ) or start(wbs[succ])

            if due is None or due > cutoff:
                continue

            refs.add(dep["id"])

            if succ in group:
                continue

            impacts[succ] = min(
                impacts.get(succ, due), due
            )
            dates.append(due)

        # Evaluate indirect exposure independently of the
        # concise direct-impact executive presentation.
        reachable = set(group)
        queue = sorted(group)
        indirect = {}
        indirect_refs = set()

        while queue:
            node = queue.pop(0)

            for pred, succ, dep in edges:
                if pred != node:
                    continue

                due = parse_day(
                    dep.get("forecast_date")
                    or dep.get("required_date")
                ) or start(wbs[succ])

                if due is None or due > cutoff:
                    continue

                if succ not in group:
                    indirect[succ] = min(
                        indirect.get(succ, due), due
                    )
                    indirect_refs.add(dep["id"])

                if succ not in reachable:
                    reachable.add(succ)
                    queue.append(succ)

        dates.extend(indirect.values())

        # If no immediate impact falls within the window,
        # retain the relevant indirect impact and traceability.
        if not impacts and indirect:
            impacts.update(indirect)
            refs.update(indirect_refs)

        if not dates and not internal_dates:
            continue

        for issue in open_issues:
            linked = references(
                issue.get("Target", ""), "WBS"
            )

            if linked & group:
                linked_issues.append(issue)
                refs.add(issue["ID"])

        # Foundation-specific terminology is applied only to
        # the actual connected foundation dependency group.
        foundation = bool(
            group & {"LIFE-M1", "WBS-004.02", "WBS-004.03"}
        )

        if foundation:
            title = "Observability foundation readiness"
        else:
            title = "; ".join(
                wbs[key]["activity"] for key in sorted(group)
            )

        constraint = "; ".join(
            issue.get("Issue", issue["ID"])
            for issue in sorted(
                linked_issues, key=lambda r: r["ID"]
            )
        )

        gate_constraints = [
            gate.get("criterion") or gate["id"]
            for gate in sorted(
                linked_gates, key=lambda r: r["id"]
            )
        ]

        if gate_constraints:
            constraint = "; ".join(
                ([constraint] if constraint else [])
                + gate_constraints
            )

        if not constraint:
            constraint = "Outstanding technical acceptance"

        checkpoints = []

        for decision in approved:
            linked_deps = references(
                combined(decision), "DEP"
            )

            if not linked_deps & refs:
                continue

            if "checkpoint" not in decision.get(
                "description", ""
            ).lower():
                continue

            refs.add(decision["id"])

            for month, number, action in re.findall(
                r"([A-Z][a-z]+) ([0-9]{1,2}):[ ]*([^.]+)",
                decision["outcome"]
            ):
                from datetime import datetime

                for year in range(asof.year - 1, cutoff.year + 1):
                    try:
                        day = datetime.strptime(
                            f"{year} {month} {number}",
                            "%Y %B %d"
                        ).date()
                    except ValueError:
                        continue

                    if asof - timedelta(days=14) <= day <= cutoff:
                        checkpoints.append((day, action.strip()))

        checkpoints = sorted(set(checkpoints))

        action = "; ".join(
            f"{day.strftime('%b')} {day.day}: {text}"
            + (" (review due)" if day <= asof else "")
            for day, text in checkpoints
        )

        if not action:
            action = (
                "Resolve blocking constraint and verify "
                "mandatory predecessor acceptance"
            )

        impact = "; ".join(
            f"{wbs[key]['activity']} "
            f"({due.strftime('%b')} {due.day})"
            for key, due in sorted(
                impacts.items(),
                key=lambda item: (item[1], item[0])
            )
        )

        if not impact:
            impact = "; ".join(
                wbs[key]["activity"]
                for key in sorted(group)
            )

        severity = max(
            [
                {"critical": 4, "high": 3, "medium": 2,
                 "low": 1}.get(
                    issue.get("Priority", "").lower(), 0
                )
                for issue in linked_issues
            ] or [0]
        )

        gate_impact = any(
            wbs[key].get("activity_type", "").lower() == "gate"
            for key in set(impacts) | set(indirect) | group
        )

        due = min(dates + internal_dates)

        candidates.append({
            "group": title,
            "constraint": constraint,
            "impact": impact,
            "action": action,
            "date": str(due),
            "status": (
                "HOLD" if foundation or linked_gates
                else "Blocked"
            ),
            "refs": " · ".join(sorted(refs)),
            "_rank": (
                -int(gate_impact),
                -severity,
                due,
                title,
                tuple(sorted(group))
            )
        })

    selected = sorted(
        candidates, key=lambda row: row["_rank"]
    )[:3]

    for row in selected:
        del row["_rank"]

    return selected
