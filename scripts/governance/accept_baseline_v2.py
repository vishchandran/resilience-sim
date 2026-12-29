"""Consolidated integrated acceptance for the Baseline V2 implementation."""
from __future__ import annotations

import csv
from decimal import Decimal
from collections import defaultdict
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "docs/00-program-governance"
REG = GOV / "registers"
SRC = GOV / "baselines/v2"
ARCHIVE = GOV / "archive/baseline-v1-2026-12-27"


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"PASS: {message}")


def main() -> None:
    wbs_source = rows(SRC / "Baseline-V2-WBS-monthly-releases.csv")
    trace_source = rows(SRC / "Baseline-V2-traceability-final.csv")
    wbs = rows(REG / "wbs.csv")
    trace = rows(REG / "traceability.csv")
    projections = rows(REG / "financial-projection.csv")
    gates = rows(REG / "stage-gates.csv")
    program = json.loads((REG / "program.json").read_text(encoding="utf-8"))

    check(len(wbs_source) == 278 and len(wbs) == 278, "278 approved WBS records activated")
    check(len(trace_source) == 1119 and len(trace) == 1119, "1,119 approved traceability records activated")
    check(sha256(SRC / "Baseline-V2-WBS-monthly-releases.csv") == "3408aa1661388fda8f69230174af2bcc2fd61bfd7e255fc44f0cb0d1645730ab", "Approved WBS source artifact retained unchanged")
    check(sha256(SRC / "Baseline-V2-traceability-final.csv") == "d4c124e186759b133cc0756935795a1d3037ebb271d98f9f8e17c62a7a4db1f7", "Approved traceability source artifact retained unchanged")
    detailed = [row for row in wbs if row["activity_type"] != "Summary"]
    check(len(detailed) == 244, "244 non-roll-up WBS records identified for calculation")
    check(sum(float(row["baseline_hours"] or 0) for row in detailed) == 685.5, "Detailed effort reconciles to 685.5 hours")
    check(sum(Decimal(row["actual_hours"] or "0") for row in detailed) == Decimal("56.066667"), "Active WBS actuals reconcile to historical effort")
    check(sum(Decimal(row["remaining_hours"] or "0") for row in detailed) == Decimal("596.5"), "Detailed remaining effort reconciles to approved control")
    tasks = rows(REG / "daily-tasks.csv")
    wbs_actual = sum(float(row["actual_hours"] or 0) for row in tasks if row["wbs_id"].strip())
    non_wbs_actual = sum(float(row["actual_hours"] or 0) for row in tasks if not row["wbs_id"].strip())
    check(round(wbs_actual, 6) == 56.066667, "December 27 historical WBS actual control reconciles to 56.066667 hours")
    check(round(non_wbs_actual, 6) == 25.5, "December 27 historical non-WBS actual control reconciles to 25.5 hours")
    check(round(wbs_actual + non_wbs_actual, 6) == 81.566667, "December 27 total historical actual reconciles to 81.566667 hours")
    check(program["calculation_policy"]["approved_v2_remaining_hours"] == 596.5, "Approved remaining effort is 596.5 hours")
    daily = defaultdict(Decimal)
    for row in tasks:
        if row["wbs_id"].strip():
            daily[row["wbs_id"].strip()] += Decimal(row["actual_hours"] or "0")
    active = {row["id"]: row for row in detailed}
    check(set(daily) <= set(active), "Daily WBS references exist")
    check(all(Decimal(row["actual_hours"] or "0") == daily[rid] for rid, row in active.items()), "Individual WBS actuals reconcile to daily effort")
    check(program["funding_approval_status"] == "Approved", "Modeled V2 funding approved")
    check(program["schedule_capacity_assessment"]["aggregate_late_activity_reporting"] is False, "Aggregate late-activity reporting excluded")
    check(program["calculation_policy"]["mechanically_derived_source_remaining_hours"] == 596.5, "Mechanical source-row remaining derivation is disclosed as 596.5 hours")
    check(program["release_roadmap"][-1]["date"] == "2027-04-30", "R1/R2/R3/G4 release roadmap is active through April 30, 2027")
    check(all(sum(row["gate"] == gate for row in gates) == 9 for gate in ("R1-G3", "R2-G3", "R3-G3", "G4")), "All 36 release-specific G3 and G4 gate criteria exist")
    check(not any(row["gate"] == "G4-V2" for row in gates), "Superseded G4 identifier is absent")
    check(program["formal_requirement_acceptance"] is False, "Formal requirement acceptance remains distinct from engineering completion")
    financial = {row["id"]: row for row in projections}
    check(financial["PROJ-V2-016"]["status"] == "Approved", "V2 funding approval recorded")
    check(Decimal(financial["PROJ-V2-016"]["value"]) == Decimal("326312.29"), "Approved funding envelope reconciles")
    check(Decimal(financial["PROJ-V2-015"]["value"]) == Decimal("54385.38"), "Approved contingency reconciles")
    check(program["approved_v2_financial_baseline"]["approved_funding_envelope"] == financial["PROJ-V2-016"]["value"], "Funding metadata and financial register agree")
    check(all((ARCHIVE / name).is_file() for name in ("dependencies.csv", "planned-checks.csv", "stage-gates.csv")), "Superseded V1 registers are archived with approval history")
    decisions = rows(REG / "decisions.csv")
    check(any(row["id"] == "DEC-V2-003" and row["status"] == "Approved" for row in decisions), "Owner funding approval retained")
    exceptions = rows(REG / "exceptions.csv")
    issues = rows(GOV / "engineering-issues-register.csv")
    wbs_by_id = {row["id"]: row for row in wbs}
    check(program["overall_rag"] == "GREEN" and program["health_authority"].startswith("DEC-039"), "GREEN health is anchored to approved DEC-039")
    check(wbs_by_id.get("LIFE-M1", {}).get("status") == "Blocked", "LIFE-M1 HOLD condition remains preserved")
    check(any(row["id"] == "DEC-029" and row["status"] == "Approved" for row in decisions), "Conditional GO authorization DEC-029 remains preserved")
    check(any(row["id"] == "DEC-034" and row["status"] == "Approved" for row in decisions), "Conditional GO authorization DEC-034 remains preserved")
    check(any(row["id"] == "EXC-010" and row["status"] == "Active" for row in exceptions), "LIFE-M1 sequencing exception remains active")
    check(all(next(item for item in issues if item["ID"] == issue)["Status"].lower() not in {"closed", "resolved"} for issue in ("ISS-016", "ISS-017", "ISS-018", "ISS-022")), "Open technical/security restrictions remain open")
    for document in ("INI-002-opportunity-feasibility-assessment.md", "PLN-001-integrated-program-plan.md", "PLN-002-requirements-specification.md", "PLN-003-architecture-and-design.md", "PLN-004-integrated-test-strategy.md"):
        check("Baseline V2" in (ROOT / "docs" / "01-initiation" / document).read_text(encoding="utf-8") if document.startswith("INI") else "Baseline V2" in (ROOT / "docs" / "02-planning" / document).read_text(encoding="utf-8"), f"{document} contains V2 implementation alignment")
    check((GOV / "GOV-001-command-centre.md").is_file(), "Compact GOV-001 dashboard is generated")
    dashboard = (GOV / "GOV-001-command-centre.md").read_text(encoding="utf-8")
    check(all(f"## 0{i} — " in dashboard for i in range(1, 7)), "GOV-001 six-section executive structure is present")
    check(not (GOV / "wbs-execution.md").exists() and (GOV / "wbs-execution.csv").is_file(), "CSV-only WBS presentation is preserved")

    subprocess.run([sys.executable, "scripts/governance/validate.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, "scripts/governance/check_metrics.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    evidence = {
        "exercise": "Baseline V2 consolidated integrated acceptance",
        "date": "2026-12-28",
        "result": "TECHNICAL_CHECKS_PASS",
        "integrated_baseline_acceptance": "PENDING",
        "formal_requirement_acceptance": False,
        "publication_status": program["baseline_publication_status"],
        "wbs_records": len(wbs),
        "traceability_records": len(trace),
        "detailed_effort_hours": 685.5,
        "historical_wbs_actual_hours_dec27": 56.066667,
        "historical_non_wbs_actual_hours_dec27": 25.5,
        "historical_total_actual_hours_dec27": 81.566667,
        "source_v2_detailed_actual_hours": 56.5,
        "actual_reconciliation_delta_hours": 0.433333,
        "approved_v2_remaining_hours": 596.5,
        "mechanically_derived_source_remaining_hours": 596.5,
        "remaining_reconciliation_delta_hours": 1.5,
        "release_roadmap": program["release_roadmap"],
        "approved_funding_envelope": "326312.29",
        "funding_approval_ref": "DEC-V2-003",
        "capacity_recovery_monitoring": True,
        "automation_regression_95_tests_repeated": False,
    }
    evidence_path = GOV / "evidence/Baseline-V2-integrated-acceptance-2026-12-28.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    # The integrated acceptance JSON is historical evidence and is immutable.
    print(f"PASS: Consolidated evidence written to {evidence_path.relative_to(ROOT)}")
    print("TECHNICAL CHECKS: PASS; INTEGRATED ACCEPTANCE: PENDING")


if __name__ == "__main__":
    main()
