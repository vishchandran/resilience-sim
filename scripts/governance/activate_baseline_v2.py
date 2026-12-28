"""Activate approved Baseline V2 artifacts as compatibility registers."""
from __future__ import annotations

import csv
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "docs/00-program-governance"
REG = GOV / "registers"
SOURCE = GOV / "baselines/v2"
ARCHIVE = GOV / "archive/baseline-v1-2026-12-27"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: row.get(field, "") for field in fields} for row in rows)


def fmt(value: float) -> str:
    return f"{value:g}"


def is_summary(wbs_id: str) -> bool:
    return bool(re.fullmatch(r"WBS-\d+", wbs_id))


def phase_for(row: dict[str, str]) -> str:
    rid, activity = row["WBS ID"], row["Activity"].lower()
    if rid == "LIFE-G1": return "Initiation"
    if rid in {"PLAN-1", "PLAN-2", "PLAN-3", "LIFE-G2"}: return "Planning"
    if any(term in activity for term in ("production release", "production reconciliation", "remove simulation", "post-cleanup", "release exit", "formal production validation")): return "Production"
    if any(term in activity for term in ("operational transition", "consolidated closure")) or rid == "LIFE-G4": return "Warranty"
    if row["Planned Start"] >= "2027-03-22" and any(term in activity for term in ("prepare isolated", "rehearse", "security clearance", "readiness review")): return "Pre-Production"
    if row["Planned Start"] >= "2027-04-30": return "Warranty"
    return "Execution"


def activity_type(row: dict[str, str]) -> str:
    rid = row["WBS ID"]
    if "g3" in rid.lower() or rid == "LIFE-G4": return "Gate"
    if rid.startswith(("LIFE-", "PLAN-")) or rid.endswith("-KT-SIGN") or "-DOC-" in rid: return "Milestone"
    return "Summary" if is_summary(rid) else "Activity"


def main() -> None:
    raise SystemExit(
        "Baseline V2 migration has already been performed. "
        "Reactivation is prohibited because it would overwrite "
        "reconciled historical execution and governance records."
    )


def historical_migration_implementation() -> None:
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    preserved = ["dependencies.csv", "planned-checks.csv", "stage-gates.csv"]
    for name in preserved:
        if not (ARCHIVE / name).exists():
            shutil.copy2(REG / name, ARCHIVE / name)
    (ARCHIVE / "README.md").write_text(
        "# Baseline V1 governance register archive\n\n"
        "Historical dependency, planned-check and stage-gate registers superseded by Baseline V2.\n",
        encoding="utf-8",
    )
    (ARCHIVE / "manifest.json").write_text(json.dumps({
        "archived_on": "2026-12-28",
        "source_commit": "14a0172724431eaac06a8d62fcbfd37faa100853",
        "automation_checkpoint": "eed9715d4f97f1d15bb31fe92042a495cfede05",
        "preserved_records": preserved,
    }, indent=2) + "\n", encoding="utf-8")

    source_wbs = read_csv(SOURCE / "Baseline-V2-WBS-monthly-releases.csv")
    source_trace = read_csv(SOURCE / "Baseline-V2-traceability-final.csv")
    old_wbs = {row["id"]: row for row in read_csv(REG / "wbs.csv")}
    used_ids = {row["WBS ID"] for row in source_wbs}
    dependents: defaultdict[str, list[str]] = defaultdict(list)
    for row in source_wbs:
        for predecessor in filter(None, (item.strip() for item in row["Depends On"].split(";"))):
            if predecessor in used_ids: dependents[predecessor].append(row["WBS ID"])

    requirement_refs: defaultdict[str, list[str]] = defaultdict(list)
    for trace in source_trace:
        for ref in filter(None, (trace["Candidate engineering WBS"] + ";" + trace["Candidate validation WBS"]).split(";")):
            if trace["Requirement ID"] and trace["Requirement ID"] not in requirement_refs[ref]: requirement_refs[ref].append(trace["Requirement ID"])

    wbs_fields = ["id", "parent_id", "phase", "workstream", "activity", "team", "accountable", "baseline_start", "baseline_end", "forecast_start", "forecast_end", "actual_start", "actual_end", "baseline_hours", "remaining_hours", "actual_hours", "completion_pct", "status", "critical_path", "requirement_refs", "deliverable", "acceptance_condition", "change_ref", "technical_float_hours", "activity_type", "predecessors", "successors", "technical_predecessors", "total_float_hours", "free_float_hours", "duration_work_hours", "start_work_hour", "finish_work_hour", "resource_predecessor", "schedule_note"]
    wbs_rows = []
    for source in source_wbs:
        rid = source["WBS ID"]
        parent = rid.split(".", 1)[0] if re.match(r"^WBS-\d+\.\d+", rid) and rid.split(".", 1)[0] in used_ids else ""
        planned, actual = float(source["Planned Effort (h)"] or 0), float(source["Actual Effort (h)"] or 0)
        status = source["Status"]
        remaining = 0.0 if status == "Complete" else max(planned - actual, 0.0)
        pct = 100.0 if status == "Complete" else (actual / planned * 100 if planned else 0.0)
        predecessors = source["Depends On"]
        ws = source["WS/Rlse"].split("/", 1)[0] if source["WS/Rlse"] else ""
        wbs_rows.append({
            "id": rid, "parent_id": parent, "phase": phase_for(source), "workstream": ws,
            "activity": source["Activity"], "team": old_wbs.get(rid, {}).get("team") or ws or "Program Governance",
            "accountable": old_wbs.get(rid, {}).get("accountable") or ws or "Program Owner",
            "baseline_start": source["Planned Start"], "baseline_end": source["Planned End"],
            "forecast_start": source["Planned Start"], "forecast_end": source["Planned End"],
            "actual_start": source["Actual Start"], "actual_end": source["Actual End"],
            "baseline_hours": fmt(planned), "remaining_hours": fmt(remaining),
            "actual_hours": fmt(actual) if source["Actual Effort (h)"] else "", "completion_pct": fmt(pct),
            "status": status, "critical_path": "", "requirement_refs": ";".join(requirement_refs[rid]),
            "deliverable": source["Activity"],
            "acceptance_condition": "Formal requirement acceptance requires release evidence and authorized G3 review; engineering completion alone is not acceptance.",
            "change_ref": "", "technical_float_hours": "", "activity_type": activity_type(source),
            "predecessors": predecessors, "successors": ";".join(dependents.get(rid, [])),
            "technical_predecessors": predecessors, "total_float_hours": "", "free_float_hours": "",
            "duration_work_hours": fmt(planned), "start_work_hour": "", "finish_work_hour": "",
            "resource_predecessor": predecessors.split(";", 1)[0] if predecessors else "",
            "schedule_note": "Baseline V2 approved source projection; technical float is not resource capacity. Cumulative regression, mandatory security controls and formal acceptance remain required.",
        })
    write_csv(REG / "wbs.csv", wbs_fields, wbs_rows)

    trace_fields = list(source_trace[0]) + ["id", "business_objective", "architecture_ref", "wbs_id", "test_id", "evidence_ref", "validation_status", "requirement_text", "review_status"]
    trace_rows = []
    for source in source_trace:
        combined = ";".join(filter(None, [source["Candidate engineering WBS"], source["Candidate validation WBS"]]))
        trace_rows.append({**source, "id": f"V2-{source['Trace ID']}-{source['Release']}", "business_objective": source["Requirement ID"].split("-", 1)[0] if source["Requirement ID"] else "GOV", "architecture_ref": "PLN-003 / approved requirement baseline", "wbs_id": combined or "GOV-TRACEABILITY", "test_id": source["Original planned check"] or f"V2-{source['Trace ID']}-{source['Release']}", "evidence_ref": source["Release evidence"], "validation_status": source["Formal test status"], "requirement_text": source["Requirement / expectation"], "review_status": source["Applicability review"]})
    write_csv(REG / "traceability.csv", trace_fields, trace_rows)

    deps, dep_number = [], 1
    for row in source_wbs:
        for predecessor in filter(None, (item.strip() for item in row["Depends On"].split(";"))):
            deps.append({"id": f"DEP-V2-{dep_number:04d}", "predecessor": predecessor, "successor": row["WBS ID"], "type": "FS technical", "lag_days": "0", "required_date": row["Planned Start"], "forecast_date": row["Planned Start"], "owner": "Program Owner", "status": "Derived", "resolution": "Derived from approved Baseline V2; validate at applicable release gate."})
            dep_number += 1
    write_csv(REG / "dependencies.csv", ["id", "predecessor", "successor", "type", "lag_days", "required_date", "forecast_date", "owner", "status", "resolution"], deps)

    checks = []
    for source in source_trace:
        checks.append({"test_id": f"V2-{source['Trace ID']}-{source['Release']}", "requirement_id": source["Requirement ID"], "wbs_id": ";".join(filter(None, [source["Candidate validation WBS"], source["Candidate engineering WBS"]])) or "GOV-TRACEABILITY", "expected": source["Requirement / expectation"], "status": source["Formal test status"], "evidence_ref": source["Release evidence"], "test_strategy_ref": f"PLN-004 / {source['Release']}-G3"})
    write_csv(REG / "planned-checks.csv", ["test_id", "requirement_id", "wbs_id", "expected", "status", "evidence_ref", "test_strategy_ref"], checks)

    gates = read_csv(ARCHIVE / "stage-gates.csv")
    criteria = ["Scope and mandatory requirements mapped", "Architecture and interfaces reconciled", "Cumulative regression plan retained", "Security controls and release clearance planned", "Capacity and performance evidence planned", "UAT/OAT and financial reconciliation planned", "Operational handover and cleanup planned", "Release evidence package complete"]
    for gate, due in [("R1-G3", "2027-02-26"), ("R2-G3", "2027-03-31"), ("R3-G3", "2027-04-29"), ("G4-V2", "2027-04-30")]:
        for index, criterion in enumerate(criteria, 1): gates.append({"id": f"{gate}-C{index:02d}", "gate": gate, "criterion": criterion, "evidence": "Baseline V2 release evidence; formal acceptance pending", "owner": "Program Owner", "due_date": due, "status": "Planned", "approval_date": "", "authority": "Program Owner", "record_type": "Acceptance condition"})
        gates.append({"id": f"{gate}-AUTH", "gate": gate, "criterion": "Formal release authorization", "evidence": "All mandatory sign-offs accepted", "owner": "Program Owner", "due_date": due, "status": "Pending", "approval_date": "", "authority": "Program Owner", "record_type": "Authorization"})
    write_csv(REG / "stage-gates.csv", ["id", "gate", "criterion", "evidence", "owner", "due_date", "status", "approval_date", "authority", "record_type"], gates)

    capacity = [{"date": row["Planned Start"], "week": "V2", "activity": row["WBS ID"], "kind": "Human", "hours": row["Planned Effort (h)"]} for row in source_wbs if not is_summary(row["WBS ID"]) and float(row["Planned Effort (h)"] or 0)]
    write_csv(REG / "daily-capacity.csv", ["date", "week", "activity", "kind", "hours"], capacity)

    program = json.loads((REG / "program.json").read_text(encoding="utf-8"))
    program.update({"governance_version": "2.0", "reporting_date": "2026-12-28", "overall_rag": "GREEN", "health_authority": "DEC-039 — December 27 EOD program health", "current_phase": "03 — Execution", "previous_gate": "G2 — Approved", "next_gate": "R1-G3 — Release 1 production authorization", "baseline_version": "V2", "baseline_source_commit": "14a0172724431eaac06a8d62fcbfd37faa100853", "baseline_publication_status": "Pending explicit final approval", "formal_requirement_acceptance": False, "release_roadmap": [{"release": "R1", "scope": "GMT + Foundational Resilience", "date": "2027-02-26", "gate": "R1-G3"}, {"release": "R2", "scope": "Wire + Distributed Resilience", "date": "2027-03-31", "gate": "R2-G3"}, {"release": "R3", "scope": "Enterprise + Cyber Resilience", "date": "2027-04-29", "gate": "R3-G3"}, {"release": "G4", "scope": "Program Closure", "date": "2027-04-30", "gate": "G4"}], "calculation_policy": {"raw_source_effort_hours": 1298.0, "detailed_activity_effort_hours": 685.5, "detailed_records_used_for_calculation": 244, "rollup_rows_excluded_from_totals": 34, "dec27_historical_wbs_actual_hours": 56.066667, "dec27_historical_non_wbs_actual_hours": 25.5, "dec27_historical_total_actual_hours": 81.566667, "approved_v2_candidate_remaining_hours": 595.0, "source_v2_detailed_actual_hours": 56.5, "mechanically_derived_source_remaining_hours": 596.5, "actual_reconciliation_delta_hours": 0.433333, "remaining_reconciliation_delta_hours": 1.5, "actuals_preserved_from_v2_source": True}})
    (REG / "program.json").write_text(json.dumps(program, indent=2) + "\n", encoding="utf-8")

    projections = [
        {"id": "PROJ-V2-001", "metric": "Raw approved V2 source effort", "value": "1298", "unit": "hours", "basis": "All 278 source rows; includes 34 roll-up rows", "status": "Reconciled", "owner": "Program Owner", "approval_ref": "Baseline V2 artifact"},
        {"id": "PROJ-V2-002", "metric": "Detailed V2 delivery effort", "value": "685.5", "unit": "hours", "basis": "244 non-roll-up WBS records used by calculations", "status": "Reconciled", "owner": "Program Owner", "approval_ref": "Baseline V2 artifact"},
        {"id": "PROJ-V2-003", "metric": "Historical actual effort preserved", "value": "56.5", "unit": "hours", "basis": "V2 source actual effort on detailed activities", "status": "Reconciled", "owner": "Program Owner", "approval_ref": "Baseline V2 artifact"},
        {"id": "PROJ-V2-004", "metric": "Approved funding currently registered", "value": "233000", "unit": "CAD", "basis": "FIN-1 through FIN-3", "status": "Approved historical baseline", "owner": "Program Owner", "approval_ref": "V1 financial baseline"},
        {"id": "PROJ-V2-005", "metric": "Indicative V2 funding at existing blended rate", "value": "274932", "unit": "CAD", "basis": "685.5h × CAD 401.07/h; modeled only", "status": "Unapproved — escalate", "owner": "Program Owner", "approval_ref": "Requires funding decision"},
        {"id": "PROJ-V2-006", "metric": "Indicative funding gap", "value": "41932", "unit": "CAD", "basis": "Modeled V2 requirement less approved registered funding", "status": "Unapproved — escalate", "owner": "Program Owner", "approval_ref": "Requires funding decision"},
    ]
    write_csv(REG / "financial-projection.csv", ["id", "metric", "value", "unit", "basis", "status", "owner", "approval_ref"], projections)
    write_csv(REG / "baseline-v2-reconciliation.csv", ["id", "metric", "value", "unit", "source", "status", "explanation"], [
        {"id": "RECON-V2-001", "metric": "Historical WBS actual — Dec 27 control", "value": "56.066667", "unit": "hours", "source": "daily-tasks.csv WBS-linked rows", "status": "Approved control", "explanation": "Use for historical reporting; V2 source detailed fields total 56.5h, a disclosed +0.433333h reconciliation delta."},
        {"id": "RECON-V2-002", "metric": "Historical non-WBS actual — Dec 27 control", "value": "25.5", "unit": "hours", "source": "daily-tasks.csv non-WBS rows", "status": "Approved control", "explanation": "Retained as historical non-WBS effort and not folded into WBS completion."},
        {"id": "RECON-V2-003", "metric": "Total historical actual — Dec 27 control", "value": "81.566667", "unit": "hours", "source": "WBS actual + non-WBS actual", "status": "Approved control", "explanation": "56.066667h + 25.5h; non-WBS effort is not a scope or WBS baseline change."},
        {"id": "RECON-V2-004", "metric": "Approved V2 candidate remaining effort", "value": "595", "unit": "hours", "source": "December 27 governance baseline / approved V2 candidate control", "status": "Approved control", "explanation": "Report 595h; prior 596.5h was a mechanical derivation from source row status and actual fields, disclosed but not substituted."},
        {"id": "RECON-V2-005", "metric": "Detailed V2 baseline", "value": "685.5", "unit": "hours", "source": "Baseline-V2-WBS-monthly-releases.csv", "status": "Verified", "explanation": "244 non-roll-up records; 34 parent roll-ups excluded from totals to prevent double-counting."},
    ])

    def append_register(name: str, fields: list[str], row: dict[str, str]) -> None:
        rows = read_csv(REG / name)
        if any(item.get("id") == row["id"] for item in rows):
            return
        rows.append(row)
        write_csv(REG / name, fields, rows)

    append_register("assumptions.csv", ["id", "description", "impact_if_invalid", "validation_method", "owner", "due_date", "status", "resolution"], {
        "id": "ASM-V2-001", "description": "Detailed V2 effort of 685.5h can be delivered by the available human capacity through 2027-04-30", "impact_if_invalid": "Release dates or scope require rebaseline", "validation_method": "Owner capacity confirmation and release-by-release actuals", "owner": "Program Owner", "due_date": "2026-12-29", "status": "Open", "resolution": "Unapproved capacity assumption escalated in financial-projection.csv",
    })
    append_register("assumptions.csv", ["id", "description", "impact_if_invalid", "validation_method", "owner", "due_date", "status", "resolution"], {
        "id": "ASM-V2-002", "description": "Existing registered funding of CAD 233,000 is sufficient for the detailed V2 effort", "impact_if_invalid": "Funding gap or scope/schedule rebaseline", "validation_method": "Program Owner funding decision", "owner": "Program Owner", "due_date": "2026-12-29", "status": "Open", "resolution": "Indicative gap CAD 41,932; no funding assumed",
    })
    append_register("decisions.csv", ["id", "description", "options", "outcome", "rationale", "authority", "due_date", "approval_date", "status", "source"], {
        "id": "DEC-V2-001", "description": "Approve V2 capacity and funding reconciliation", "options": "Approve additional funding; reduce/resequence scope; or confirm capacity and funding", "outcome": "Pending Program Owner decision", "rationale": "Detailed V2 effort exceeds the registered V1 funding model by an indicative CAD 41,932", "authority": "Program Owner", "due_date": "2026-12-29", "approval_date": "", "status": "Pending", "source": "Baseline V2 financial-projection.csv",
    })
    append_register("artifacts.csv", ["id", "title", "version", "phase", "owner", "approval_date", "status", "path"], {
        "id": "BASE-V2-WBS", "title": "Baseline V2 WBS monthly releases", "version": "2.0", "phase": "02", "owner": "Program Owner", "approval_date": "2026-12-28", "status": "Approved source", "path": "docs/00-program-governance/baselines/v2/Baseline-V2-WBS-monthly-releases.csv",
    })
    append_register("artifacts.csv", ["id", "title", "version", "phase", "owner", "approval_date", "status", "path"], {
        "id": "BASE-V2-TRACE", "title": "Baseline V2 traceability", "version": "2.0", "phase": "02", "owner": "Program Owner", "approval_date": "2026-12-28", "status": "Approved source", "path": "docs/00-program-governance/baselines/v2/Baseline-V2-traceability-final.csv",
    })
    print(f"Activated Baseline V2: {len(source_wbs)} WBS records, {len(source_trace)} traceability records")


if __name__ == "__main__": main()
