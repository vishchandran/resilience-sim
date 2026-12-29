"""Compact six-section GOV-001 executive dashboard."""
from management_attention import select_blockers

def _half(value):
    return f"{round(float(value) * 2) / 2:.1f}h"

def _money(value):
    return f"CAD {round(float(value)):,.0f}"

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
    base_cost, forecast_cost = float(ctx["base_cost"]), float(ctx["forecast"])
    spent, reserve, drawn = float(ctx["spent"]), float(ctx["reserve"]), float(ctx["drawn"])
    funding = float(program["approved_v2_financial_baseline"]["approved_funding_envelope"])
    pct = lambda v: f"{round(v * 100):.0f}%"

    summary = [text(24, 34, "Executive Status", 22, "#18344E", 700)]
    cards = [("Overall health", program["overall_rag"], "#15803D"), ("Planned completion", pct(planned_pct), "#315F9B"), ("Earned completion", pct(earned_pct), "#15803D"), ("Actual effort consumed", pct(actual_pct), "#64748B"), ("Schedule variance", f"{variance_pp:+.0f} pp", "#15803D" if variance_pp >= 0 else "#B91C1C")]
    for i, (name, value, color) in enumerate(cards):
        x, y = 24 + (i % 3) * 178, 54 + (i // 3) * 92
        summary += [rect(x, y, 164, 76), text(x + 12, y + 24, name, 12, "#64748B"), text(x + 12, y + 57, value, 24, color, 700)]
    summary += [text(24, 250, "Phase", 12, "#64748B"), text(110, 250, "Execution — Release 1", 15, "#18344E", 700), text(24, 278, "Foundation readiness", 12, "#64748B"), text(160, 278, "HOLD — Mitigation available", 15, "#B45309", 700)]
    save("exec-summary.svg", 560, 310, summary, "Executive status")

    roadmap = [text(24, 32, "Release roadmap and milestones", 20, "#18344E", 700)]
    milestones = ["Engineering Complete", "SIT Sign-off", "Release Evidence Sign-off", "G3 Authorization", "Production Deployment", "Release Exit"]
    y = 60
    for release in [r for r in program["release_roadmap"] if r["release"] != "G4"]:
        rel = release["release"]
        members = [r for r in activities if rel in r.get("workstream", "") or rel in r.get("release", "") or rel in r.get("phase", "")]
        rel_base = sum(float(r["baseline_hours"] or 0) for r in members)
        rel_earned = sum(float(r["baseline_hours"] or 0) * float(r.get("completion_pct") or 0) / 100 for r in members)
        value = round(rel_earned / rel_base * 100) if rel_base else 0
        roadmap += [rect(20, y, 520, 112), text(34, y + 23, f"{rel} — {release['scope']}", 15, "#18344E", 700), text(526, y + 23, f"{value}%", 15, "#15803D" if value else "#64748B", 700, "end")]
        for i, milestone in enumerate(milestones):
            x, yy = 34 + (i % 3) * 168, y + 48 + (i // 3) * 28
            roadmap += [rect(x, yy - 14, 154, 22, "#E2E8F0", "#CBD5E1", 5), text(x + 77, yy + 1, milestone, 9, "#475569", 600, "middle")]
        y += 124
    roadmap += [rect(20, y, 520, 52), text(34, y + 21, "G4 — Project Closure", 14, "#18344E", 700), text(526, y + 21, "Planned — 2027-04-30", 12, "#64748B", 400, "end")]
    save("exec-timeline.svg", 560, y + 70, roadmap, "Release roadmap and milestones")

    def bars(name, title, rows):
        elements, maximum = [text(24, 32, title, 20, "#18344E", 700)], max(v for _, v, _ in rows) or 1
        for i, (label, value, color) in enumerate(rows):
            yy = 66 + i * 48
            elements += [text(24, yy, label, 13, "#475569"), rect(210, yy - 15, 290, 20, "#E2E8F0", "#CBD5E1", 5), rect(210, yy - 15, 290 * value / maximum, 20, color, color, 5), text(520, yy, _half(value), 13, "#18344E", 700, "end")]
        save(name, 560, 80 + len(rows) * 48, elements, title)
    bars("exec-effort.svg", "Delivery and effort performance", [("Approved baseline", baseline, "#18344E"), ("Forecast total", forecast, "#315F9B"), ("Actual effort", actual, "#64748B"), ("Remaining effort", remaining, "#94A3B8")])
    bars("exec-budget.svg", "Financial performance", [("Approved cost baseline", base_cost, "#18344E"), ("Forecast modeled cost", forecast_cost, "#15803D")])

    blockers = select_blockers(data, ctx["engineering_issues"], ctx["asof"])
    blocker_lines = ["No material delivery blockers identified within the next 14 days."] if not blockers else [f"**{b['group']}** — Constraint: {b['constraint']}. Impact: {b['impact']}. Required action: {b['action']}. Date: {b['date']}. Status: {b['status']}. References: {b['refs']}." for b in blockers]
    md = ["# Enterprise Resilience Simulation Program", "## GOV-001 — Executive Command Centre V2", "", "## 01 — Executive Status", "", "![Executive status](assets/exec-summary.svg)", "", f"**Program health:** {program['overall_rag']} under DEC-039.", f"**Planned completion:** {pct(planned_pct)} · **Earned completion:** {pct(earned_pct)} · **Actual effort consumed:** {pct(actual_pct)} · **Schedule variance:** {variance_pp:+.0f} percentage point.", "**Current phase:** Execution — Release 1 · **Foundation readiness:** HOLD — Mitigation available.", "Engineering progress does not constitute formal requirement acceptance. Existing HOLDs, conditional GO authorizations, open issues and security restrictions remain active.", "", "## 02 — Release Delivery Roadmap & Milestones", "", "![Release roadmap](assets/exec-timeline.svg)", "", "Release Exit is the final release milestone. G3 authorization, production validation, cleanup and operational handover remain separate required controls.", "", "## 03 — Delivery & Effort Performance", "", "![Effort performance](assets/exec-effort.svg)", "", f"**Forecast variance:** {'+' if baseline >= forecast else '-'}{_half(abs(baseline - forecast))} forecast {'saving against' if baseline >= forecast else 'overrun against'} approved baseline.", "Time-phased planned effort uses detailed non-roll-up WBS effort and approved working-day dates; the capacity register is not treated as proof of available capacity.", "", "## 04 — Financial Performance", "", f"**Approved funding envelope:** {_money(funding)}", "", "![Financial performance](assets/exec-budget.svg)", "", table(["Component", "Modeled amount"], [("Actual modeled cost", _money(spent)), ("Remaining forecast modeled cost", _money(forecast_cost - spent)), ("Approved contingency reserve", _money(reserve)), ("Reserve utilized", _money(drawn))]), "", f"**Forecast variance:** {'+' if base_cost >= forecast_cost else '-'}{_money(abs(base_cost - forecast_cost))} forecast {'saving against' if base_cost >= forecast_cost else 'overrun against'} approved cost baseline. These are modeled program costs, not cash transactions.", "", "## 05 — Management Attention", ""] + blocker_lines + ["", "## 06 — Supporting Governance Records", ""]
    support = [("Risks & Assumptions", "[Risk register](registers/risks.csv) · [Assumptions register](registers/assumptions.csv)"), ("Issues & Dependencies", "[Issues register](engineering-issues-register.csv) · [Dependencies register](registers/dependencies.csv)"), ("Decisions, Changes & Exceptions", "[Decisions](registers/decisions.csv) · [Changes](registers/changes.csv) · [Exceptions](registers/exceptions.csv)"), ("Baseline Reconciliation & Methodology", "[Baseline reconciliation](registers/baseline-v2-reconciliation.csv) · [Financial projection](registers/financial-projection.csv) · Detailed calculations exclude 34 parent roll-ups; historical actual reconciliation and capacity limitations are retained."), ("Requirements Traceability & Acceptance", "[Traceability](registers/traceability.csv) · [WBS CSV](wbs-execution.csv) · Formal requirement acceptance remains false until authorized release evidence exists.")]
    for title, content in support:
        md += ["<details>", f"<summary>{title}</summary>", "", content, "", "</details>", ""]
    md += ["[Authoritative WBS CSV](wbs-execution.csv) · [Governance registers](registers/)", ""]
    dashboard.write_text("\n".join(md), encoding="utf-8")
