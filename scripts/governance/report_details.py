"""Supporting sections for the authoritative GOV-001 report."""

import re


def extract(source, heading, required=True):
    """Extract a Markdown section up to the next peer or parent heading."""
    pattern = (
        r"(?m)^(#{2,6}) (?:\d+\.\s+)?"
        + heading
        + r"[ \\t]*$"
    )
    match = re.search(pattern, source)

    if not match:
        if required:
            raise ValueError("Missing governance section: " + heading)
        return ""

    level = len(match.group(1))
    rest = source[match.end():]
    boundary = re.search(
        r"(?m)^#{1," + str(level) + r"} ",
        rest
    )
    return rest[:boundary.start()].strip() if boundary else rest.strip()


def subsection(title, content):
    return "### " + title + "\n\n" + content.strip()


def collapse(title, content):
    return [
        "<details>",
        "<summary>" + title + "</summary>",
        "",
        content.strip(),
        "",
        "</details>",
        ""
    ]


def build_details(source):
    delivery = [
        subsection(
            "Daily tasks",
            extract(source, "Daily tasks")
        ),
        subsection(
            "Recently completed activities",
            extract(source, r"Completed — .*")
        ),
        subsection(
            "Technical sequencing sensitivity",
            extract(
                source,
                r"Technical sequencing sensitivity .*"
            )
        )
    ]

    # Preserve detailed effort-buffer figures without repeating
    # the executive effort and budget summaries.
    wbs = extract(source, "Simplified WBS")
    buffer_lines = [
        line for line in wbs.splitlines()
        if line.startswith("**")
    ]

    if not buffer_lines:
        raise ValueError("Missing effort-buffer calculations")

    financial = [
        subsection(
            "Effort-buffer calculations",
            "\n\n".join(buffer_lines)
        )
    ]

    methodology = [
        line.strip()
        for line in source.splitlines()
        if line.startswith((
            "Cost curve uses",
            "Trace mappings are",
            "Resource-constrained float",
            "Critical path and resource-constrained float",
            "Criticality and usable resource float",
            "Warranty: daily checks"
        ))
    ]

    if not methodology:
        raise ValueError("Missing reporting methodology")

    attention = [
        subsection(
            "Assumptions requiring validation",
            extract(source, "Assumptions requiring validation")
        ),
        subsection(
            "Decisions requiring attention",
            extract(source, "Decisions requiring attention")
        ),
        subsection(
            "Governance items due or overdue",
            extract(source, "Overdue items")
            + "\n\n"
            + extract(source, "Upcoming items — next seven days")
        )
    ]

    g2 = extract(source, "G2 readiness")
    g2 = g2.split("### Requirements traceability", 1)[0]

    g2 = "\n".join(
        line for line in g2.splitlines()
        if not line.startswith((
            "![",
            "**Formal G2 authorization:**"
        ))
    ).strip()

    assurance = [
        subsection(
            "Artifact approvals",
            extract(source, "Artifact approvals")
        ),
        subsection("G2 acceptance criteria", g2),
        subsection(
            "Requirements traceability",
            extract(source, "Requirements traceability")
        ),
        subsection(
            "Governance exceptions",
            extract(source, "Governance exceptions")
        )
    ]

    # Consolidate all register references into one index.
    links = sorted(set(re.findall(
        r"\[[^\]]+\]\(registers/[^)]+\.csv\)",
        source
    )))

    # Deduplicate by destination rather than display label.
    by_path = {}
    for link in links:
        path = link.split("](", 1)[1][:-1]
        by_path[path] = link

    references = "\n".join(
        "- " + link for link in by_path.values()
    )

    result = [
        "",
        "## Detailed Program Management",
        "",
        "Expand the relevant section for supporting governance "
        "information. Executive metrics are presented above.",
        ""
    ]

    for title, parts in [
        ("Delivery and schedule detail", delivery),
        ("Financial and effort detail", financial),
        ("RAID and management actions", attention),
        ("Governance and lifecycle assurance", assurance),
        (
            "Reporting methodology and source registers",
            methodology + [
                subsection("Source registers", references)
            ]
        )
    ]:
        result.extend(collapse(title, "\n\n".join(parts)))

    return result


def build_supporting_records(ctx):
    """Render five reference-only governance subsections."""
    from decimal import Decimal

    program = ctx["program"]
    data = ctx["data"]
    gov = ctx["GOV"]

    policy = program["calculation_policy"]
    capacity = program["schedule_capacity_assessment"]
    lifecycle = program["release_lifecycle_policy"]

    def link(label, target):
        if not (gov / target).is_file():
            raise ValueError(
                "Missing supporting record: " + target
            )
        return f"- [{label}]({target})"

    def links(entries):
        return [link(label, target) for label, target in entries]

    wbs = {row["id"]: row for row in data["wbs"]}
    dependencies = {
        row["id"]: row for row in data["dependencies"]
    }

    if len(dependencies) != len(data["dependencies"]):
        raise ValueError("Duplicate active dependency identity")

    # 1. Risks and assumptions.
    risks = links([
        ("Risk register", "registers/risks.csv"),
        ("Assumptions register", "registers/assumptions.csv"),
    ])

    # 2. Issues and dependencies.
    issues = links([
        ("Governance issue register", "registers/issues.csv"),
        ("Engineering issue register", "engineering-issues-register.csv"),
        ("Engineering issue detail", "engineering-issues-register.md"),
        ("Dependency register", "registers/dependencies.csv"),
    ])

    retained = program.get(
        "retained_management_dependencies", []
    )

    if retained:
        issues += ["", "**Retained dependency controls**", ""]

    for historical in sorted(retained, key=lambda r: r["id"]):
        identifier = historical["id"]
        active = dependencies.get(identifier)

        pred = historical["predecessor"]
        succ = historical["successor"]

        if pred not in wbs or succ not in wbs:
            raise ValueError(
                "Missing retained dependency endpoint: " + identifier
            )

        if active:
            for field in ("predecessor", "successor"):
                if active[field] != historical[field]:
                    raise ValueError(
                        "Conflicting dependency identity: " + identifier
                    )

        original = historical.get(
            "original_required_date",
            historical.get("required_date", "")
        )

        resolved = bool(active) and (
            active.get("status", "").strip().lower() in {
                "complete", "completed", "closed",
                "resolved", "satisfied", "cancelled",
                "withdrawn", "superseded"
            }
            or wbs[pred].get("status", "").strip().lower()
            in {"complete", "completed", "validated"}
        )

        current = (
            active.get("forecast_date")
            or active.get("required_date")
            or wbs[succ].get("forecast_start")
            or wbs[succ].get("baseline_start")
        ) if active else None

        issues += [
            f"**{identifier}** — "
            f"{wbs[pred]['activity']} → {wbs[succ]['activity']}.",
            "",
            f"- Original required date: {original}.",
            (
                "- Dependency no longer represents active blocking exposure."
                if resolved else
                f"- Current dependency exposure: {current}."
                if active else
                "- Historical control; no matching active dependency."
            ),
            f"- Historical control decision: "
            f"{historical.get('control_decision', 'See decision register')}.",
            f"- Historical control record: "
            f"{historical.get('resolution', '')}",
            f"- Migration disposition: "
            f"{historical.get('migration_disposition', '')}",
            "",
        ]

    issues += [
        "Current execution controls and recovery decisions "
        "remain governed by the active WBS, engineering issue "
        "register and approved decision register.",
    ]

    # 3. Decisions, changes and exceptions.
    decisions = links([
        ("Decision register", "registers/decisions.csv"),
        ("Change register", "registers/changes.csv"),
        ("Exception register", "registers/exceptions.csv"),
    ])

    # 4. Baseline reconciliation and methodology.
    baseline = links([
        ("Final Baseline V2 publication record",
         "Baseline-V2-final-publication-record.md"),
        ("Historical publication approval package",
         "Baseline-V2-publication-approval-package.md"),
        ("Approved Baseline V2 WBS",
         "baselines/v2/Baseline-V2-WBS-monthly-releases.csv"),
        ("Baseline reconciliation register",
         "registers/baseline-v2-reconciliation.csv"),
        ("Financial baseline", "registers/financial-baseline.csv"),
        ("Financial projection", "registers/financial-projection.csv"),
        ("Modeled cost tracker", "registers/cost-tracker.csv"),
        ("Contingency register", "registers/contingency.csv"),
        ("Daily task register", "registers/daily-tasks.csv"),
        ("Daily capacity allocation", "registers/daily-capacity.csv"),
        ("Machine workload", "registers/machine-workload.csv"),
        ("Planned checks", "registers/planned-checks.csv"),
        ("Authoritative program configuration", "registers/program.json"),
    ])

    historical_actual = Decimal(str(
        policy["dec27_historical_wbs_actual_hours"]
    ))
    source_actual = Decimal(str(
        policy["source_v2_detailed_actual_hours"]
    ))
    delta = source_actual - historical_actual

    if delta != Decimal(str(
        policy["actual_reconciliation_delta_hours"]
    )):
        raise ValueError("Historical actual reconciliation mismatch")

    basis = policy["historical_financial_basis"]

    baseline += [
        "",
        "**Calculation methodology**",
        "",
        "- Parent WBS roll-ups are excluded from effort totals.",
        "- Planned completion is time-phased over baseline "
        "working days using detailed activity effort.",
        "- Earned completion is weighted by detailed baseline "
        "effort and recorded activity completion.",
        "- Actual effort includes recorded WBS and non-WBS "
        "program effort.",
        "- Forecast effort includes actual effort and "
        "outstanding WBS and non-WBS effort.",
        "- Calculations retain full precision; executive "
        "hours are rounded to the nearest half hour, "
        "percentages to whole numbers and CAD amounts "
        "to whole dollars.",
        "- Displayed rounded components may not sum "
        "exactly to displayed totals.",
        "",
        "**Historical effort reconciliation**",
        "",
        f"- Historical WBS actual: {historical_actual}h.",
        f"- Baseline V2 source actual: {source_actual}h.",
        f"- Reconciliation difference: {delta}h.",
        "- Historical actuals remain authoritative for "
        "consumption reporting. The original source "
        "values remain preserved for auditability.",
        "",
        "Additional decimal precision is intentionally "
        "retained here for reconciliation evidence.",
        "",
        "**Financial methodology**",
        "",
        f"- Modeled hourly rate uses the historical "
        f"{basis['baseline_version']} base budget of "
        f"CAD {basis['modeled_base_budget']} divided by "
        f"{basis['baseline_effort_hours']} baseline hours.",
        "- Approved funding and contingency are fixed "
        "authorization controls, not automatically "
        "adjusted by forecast movements.",
        "- Forecast savings do not authorize reserve "
        "release; funding shortfalls do not authorize "
        "additional funding or contingency utilization.",
        "- All financial values represent modeled costs.",
        "",
        "**Capacity and schedule limitations**",
        "",
        f"- Scenario: {capacity['scenario']}.",
        f"- Forecast status: {capacity['forecast_status']}.",
        f"- Capacity validation: "
        f"{program['capacity_validation_status']}.",
        f"- Gross scenario capacity: "
        f"{capacity['gross_capacity_hours']}h.",
        f"- Gross scenario headroom: "
        f"{capacity['gross_headroom_hours']}h.",
        f"- February cumulative scenario shortfall: "
        f"{capacity['february_cumulative_shortfall_hours']}h.",
        "- Additional capacity authorized: "
        + ("Yes." if capacity["additional_capacity_authorized"]
           else "No."),
    ]

    baseline.extend(
        "- " + limitation.rstrip(".") + "."
        for limitation in capacity["limitations"]
    )

    baseline += [
        "- Scenario dates are illustrative and do not "
        "replace approved baseline commitments.",
    ]

    # 5. Requirements traceability and acceptance.
    acceptance = links([
        ("Requirements traceability register",
         "registers/traceability.csv"),
        ("Approved Baseline V2 traceability",
         "baselines/v2/Baseline-V2-traceability-final.csv"),
        ("Stage-gate register", "registers/stage-gates.csv"),
        ("Artifact register", "registers/artifacts.csv"),
        ("Authoritative WBS CSV", "wbs-execution.csv"),
    ])

    formal = program["formal_requirement_acceptance"]

    if not isinstance(formal, bool):
        raise ValueError("Invalid formal acceptance state")

    acceptance += [
        "",
        "**Formal requirements acceptance:** "
        + ("Recorded as accepted." if formal
           else "Not yet accepted."),
        "",
        "- Traceability baselining does not constitute "
        "formal requirements acceptance.",
        f"- Minimum operational transition: "
        f"{lifecycle['minimum_operational_transition_calendar_days']} "
        "calendar days.",
        f"- Release authorization: "
        f"{lifecycle['release_authorization']}.",
        f"- Production exit: {lifecycle['production_exit']}.",
        f"- Failed exit treatment: {lifecycle['failed_exit']}.",
        f"- Program closure gate: "
        f"{lifecycle['program_closure_gate']}.",
        "- Standalone warranty phase: "
        + ("Required." if lifecycle["standalone_warranty"]
           else "Not required under the approved lifecycle."),
    ]

    result = []

    for title, content in (
        ("Risks & Assumptions", risks),
        ("Issues & Dependencies", issues),
        ("Decisions, Changes & Exceptions", decisions),
        ("Baseline Reconciliation & Methodology", baseline),
        ("Requirements Traceability & Acceptance", acceptance),
    ):
        result.extend(collapse(title, "\n".join(content)))

    return result
