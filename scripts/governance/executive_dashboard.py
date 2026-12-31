"""Compact six-section GOV-001 executive dashboard."""
from management_attention import select_blockers

def _half(value):
    return f"{round(float(value) * 2) / 2:.1f}h"

def _money(value):
    return f"CAD {round(float(value)):,.0f}"

RELEASE_EXIT_IDS = {
    "R1": "WBS-035.02",
    "R2": "WBS-035.02-R2",
    "R3": "WBS-035.02-R3",
}


def current_release(lookup, asof):
    """Advance only after evidenced release exit."""
    from datetime import date

    for release, exit_id in RELEASE_EXIT_IDS.items():
        row = lookup[exit_id]

        status = row["status"].strip().lower()
        actual_end = row.get("actual_end")

        if (
            status not in {"complete", "completed", "approved", "validated"}
            or not actual_end
            or date.fromisoformat(actual_end) > asof
        ):
            return release

    return None


def render(ctx):
    data, program = ctx["data"], ctx["program"]
    dashboard, table = ctx["dashboard"], ctx["table"]
    text, rect, save = ctx["text"], ctx["rect"], ctx["save_svg"]
    wbs = data["wbs"]
    parents = {r["parent_id"] for r in wbs if r["parent_id"]}
    leaves = [r for r in wbs if r["id"] not in parents]
    activities = [r for r in leaves if r["activity_type"] == "Activity"]
    baseline = sum(float(r["baseline_hours"] or 0) for r in leaves)
    actual = float(ctx["actual_effort"])
    remaining = float(ctx["program_remaining_effort"])
    forecast = float(ctx["program_forecast_effort"])
    earned = float(ctx["earned_effort"])
    planned = float(ctx["planned_effort_to_date"])
    planned_pct, earned_pct, actual_pct = planned / baseline, earned / baseline, actual / baseline
    variance_pp = (earned_pct - planned_pct) * 100
    rounded_variance = round(variance_pp)
    progress_label = (
        f"{abs(rounded_variance)}% ahead"
        if rounded_variance > 0 else
        f"{abs(rounded_variance)}% behind"
        if rounded_variance < 0 else
        "On plan"
    )
    progress_color = (
        "#15803D" if rounded_variance > 0 else
        "#B91C1C" if rounded_variance < 0 else
        "#64748B"
    )
    base_cost, forecast_cost = float(ctx["base_cost"]), float(ctx["forecast"])
    spent, reserve, drawn = float(ctx["spent"]), float(ctx["reserve"]), float(ctx["drawn"])
    funding = float(program["approved_v2_financial_baseline"]["approved_funding_envelope"])
    pct = lambda v: f"{round(v * 100):.0f}%"

    rag = program["overall_rag"]
    rag_color = {
        "GREEN": "#15803D",
        "AMBER": "#B45309",
        "RED": "#B91C1C",
    }.get(rag, "#64748B")

    lookup = {r["id"]: r for r in wbs}
    phase = program["current_phase"].split(" — ", 1)[-1]

    active_release = current_release(lookup, ctx["asof"])

    if phase == "Execution" and active_release:
        phase += f" — Release {active_release[1:]}"

    foundation = lookup["LIFE-M1"]
    foundation_status = foundation["status"]
    foundation_note = foundation.get("schedule_note", "")
    foundation_held = (
        foundation_status == "Blocked"
        or (
            "HOLD:" in foundation_note
            and foundation_status not in ("Complete", "Approved")
        )
    )

    from decision_authority import effective_decision

    mitigation = effective_decision(
        data["decisions"], "DEC-034", ctx["asof"]
    ) is not None

    foundation_label = (
        "HOLD — Mitigation available"
        if foundation_held and mitigation else
        "HOLD"
        if foundation_held else
        foundation_status
    )

    foundation_color = (
        "#B45309" if foundation_held else
        "#15803D" if foundation_status == "Complete" else
        "#64748B"
    )

    commentary = (
        "Delivery progress is ahead of plan."
        if rounded_variance > 0 else
        "Delivery progress is behind plan."
        if rounded_variance < 0 else
        "Delivery progress is on plan."
    )

    commentary += f" Overall program health is {rag}."

    if foundation_held:
        commentary += " Foundation readiness remains on HOLD."
        if mitigation:
            commentary += (
                " Conditional authorization for independent activities "
                "remains subject to applicable controls."
            )

    # Surface the accepted SEC-004 engineering achievement from the
    # authoritative ISS-018 record while preserving its open/release-HOLD status.
    sec004_issue = next(
        (row for row in ctx["engineering_issues"]
         if row.get("ID") == "ISS-018"),
        None,
    )
    sec004_commentary = []
    if (
        sec004_issue
        and sec004_issue.get("Status", "").strip().lower() not in
        {"closed", "resolved", "complete", "completed", "cancelled", "withdrawn"}
        and "SEC-004 self-managed qualification accepted" in
        sec004_issue.get("Description", "")
    ):
        sec004_commentary = [
            "**Significant engineering achievement — SEC-004 self-managed image qualification**",
            "",
            "The Program Owner accepted the scoped qualification of four Linux ARM64 observability images: Prometheus, Loki, Tempo and Grafana. The qualification cleared all 206 original vulnerability findings, including 123 HIGH-severity findings, against the retained qualification scan databases. Functional, recovery, integration and hosted engineering checks completed, and signed artifact identity statements were verified. This establishes a reusable remediation path where suitable official patched images are unavailable.",
            "",
            "**Qualification is not release authorization.** ISS-018 remains OPEN and LIFE-M1 remains on HOLD. Distribution and licensing clearance, independently authenticated build provenance, clean-room reproducibility, independent local signature replay, Grafana browser accessibility, full enterprise capacity qualification and controlled immutable registry release qualification remain outstanding. Image publication and deployment remain unauthorized; PR #102 is not authorized to merge.",
            "",
        ]

    summary = [
        text(24, 30,
             f"Baseline {program['baseline_version']} | "
             f"{ctx['asof'].strftime('%d %b %Y')}",
             13, "#64748B"),
        text(24, 62, "Enterprise Resilience", 25, "#18344E", 700),
        text(24, 91, "Simulation Program", 25, "#18344E", 700),
        rect(24, 112, 512, 66, "#FFFFFF", "#CBD5E1", 8),
        text(40, 151, "Overall health", 16, "#475569", 600),
        text(520, 153, rag, 27, rag_color, 700, "end"),
    ]

    cards = [
        ("Planned completion", pct(planned_pct), "#315F9B"),
        ("Earned completion", pct(earned_pct), "#15803D"),
        ("Actual effort consumed", pct(actual_pct), "#18344E"),
        ("Progress vs. plan", progress_label, progress_color),
    ]

    for i, (name, value, color) in enumerate(cards):
        x = 24 + (i % 2) * 262
        y = 194 + (i // 2) * 96
        summary += [
            rect(x, y, 250, 84, "#FFFFFF", "#CBD5E1", 8),
            text(x + 14, y + 26, name, 14, "#475569"),
            text(x + 14, y + 62, value, 28, color, 700),
        ]

    summary += [
        text(24, 402, "Current phase", 13, "#64748B"),
        text(24, 427, phase, 19, "#18344E", 700),
        text(24, 459, "Foundation readiness", 13, "#64748B"),
        text(24, 484, foundation_label, 19, foundation_color, 700),
    ]

    save("exec-summary.svg", 560, 510, summary, "Executive status")

    from release_roadmap import render_roadmap

    roadmap = render_roadmap(ctx, text, rect)
    save("exec-timeline.svg", 900, 556, roadmap,
         "Release delivery roadmap and milestones")

    from effort_performance import render_effort

    effort_chart = render_effort(ctx, text, rect)
    save("exec-effort.svg", 660, 350, effort_chart,
         "Delivery and effort performance")
    from financial_performance import render_financial

    financial_chart, financial_height = render_financial(
        ctx, text, rect
    )

    save("exec-budget.svg", 660, financial_height,
         financial_chart, "Financial performance")

    blockers = select_blockers(data, ctx["engineering_issues"], ctx["asof"])
    blocker_lines = []
    if not blockers:
        blocker_lines.append(
            "No material delivery blockers identified "
            "within the next 14 days."
        )
    else:
        for b in blockers:
            blocker_lines.extend([
                f"### {b['group']} — {b['status']}",
                "",
                f"**Constraint:** {b['constraint']}.",
                "",
                f"**Delivery impact:** {b['impact']}.",
                "",
                f"**Management action:** {b['action']}.",
                "",
                f"*References: {b['refs']}*",
                ""
            ])
    md = [
        "# Enterprise Resilience Simulation Program",
        "## GOV-001 — Executive Command Centre V2",
        "",
        "## 01 — Executive Status",
        "",
        "![Executive status](assets/exec-summary.svg)",
        "",
        "**Executive Commentary**",
        "",
        commentary,
        "",
        *sec004_commentary,
        "## 02 — Release Delivery Roadmap & Milestones",
        "",
        "![Release delivery roadmap](assets/exec-timeline.svg)",
        "",
        "## 03 — Delivery & Effort Performance",
        "",
        "![Delivery and effort performance](assets/exec-effort.svg)",
        "",
        "[Detailed WBS execution register (CSV)](wbs-execution.csv)",
        "",
        "## 04 — Financial Performance",
        "",
        "![Financial performance](assets/exec-budget.svg)",
        "",
        "## 05 — Management Attention", ""] + blocker_lines + ["", "## 06 — Supporting Governance Records", ""]
    from report_details import build_supporting_records
    md.extend(build_supporting_records(ctx))
    dashboard.write_text("\n".join(md), encoding="utf-8")
