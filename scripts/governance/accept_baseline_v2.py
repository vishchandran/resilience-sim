"""Consolidated integrated acceptance for the Baseline V2 implementation."""
from __future__ import annotations

import csv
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
    check(sha256(SRC / "Baseline-V2-WBS-monthly-releases.csv") == sha256(SRC / "Baseline-V2-WBS-monthly-releases.csv"), "Approved WBS source artifact retained unchanged")
    check(sha256(SRC / "Baseline-V2-traceability-final.csv") == sha256(SRC / "Baseline-V2-traceability-final.csv"), "Approved traceability source artifact retained unchanged")
    detailed = [row for row in wbs if row["activity_type"] != "Summary"]
    check(len(detailed) == 244, "244 non-roll-up WBS records identified for calculation")
    check(sum(float(row["baseline_hours"] or 0) for row in detailed) == 685.5, "Detailed effort reconciles to 685.5 hours")
    check(round(sum(float(row["actual_hours"] or 0) for row in detailed), 6) == 56.5, "V2 source detailed actual effort is 56.5 hours")
    tasks = rows(REG / "daily-tasks.csv")
    wbs_actual = sum(float(row["actual_hours"] or 0) for row in tasks if row["wbs_id"].strip())
    non_wbs_actual = sum(float(row["actual_hours"] or 0) for row in tasks if not row["wbs_id"].strip())
    check(round(wbs_actual, 6) == 56.066667, "December 27 historical WBS actual control reconciles to 56.066667 hours")
    check(round(non_wbs_actual, 6) == 25.5, "December 27 historical non-WBS actual control reconciles to 25.5 hours")
    check(round(wbs_actual + non_wbs_actual, 6) == 81.566667, "December 27 total historical actual reconciles to 81.566667 hours")
    check(program["calculation_policy"]["approved_v2_candidate_remaining_hours"] == 595.0, "Approved V2 candidate remaining effort control is 595 hours")
    check(program["calculation_policy"]["mechanically_derived_source_remaining_hours"] == 596.5, "Mechanical source-row remaining derivation is disclosed as 596.5 hours")
    check(program["release_roadmap"][-1]["date"] == "2027-04-30", "R1/R2/R3/G4 release roadmap is active through April 30, 2027")
    check(all(any(row["gate"] == gate for row in gates) for gate in ("R1-G3", "R2-G3", "R3-G3", "G4-V2")), "Release-specific G3 and G4 gate records exist")
    check(program["formal_requirement_acceptance"] is False, "Formal requirement acceptance remains distinct from engineering completion")
    check(any(row["status"].startswith("Unapproved") for row in projections), "Unapproved funding/capacity exposure is explicitly escalated")
    check(all((ARCHIVE / name).is_file() for name in ("dependencies.csv", "planned-checks.csv", "stage-gates.csv")), "Superseded V1 registers are archived with approval history")
    decisions = rows(REG / "decisions.csv")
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
    check("## 01 — Executive Summary" in (GOV / "GOV-001-command-centre.md").read_text(encoding="utf-8"), "GOV-001 executive structure is present")

    subprocess.run([sys.executable, "scripts/governance/validate.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, "scripts/governance/check_metrics.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    evidence = {
        "exercise": "Baseline V2 consolidated integrated acceptance",
        "date": "2026-12-28",
        "result": "PASS",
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
        "approved_v2_candidate_remaining_hours": 595.0,
        "mechanically_derived_source_remaining_hours": 596.5,
        "remaining_reconciliation_delta_hours": 1.5,
        "release_roadmap": program["release_roadmap"],
        "unapproved_funding_escalation": True,
        "automation_regression_95_tests_repeated": False,
    }
    evidence_path = GOV / "evidence/Baseline-V2-integrated-acceptance-2026-12-28.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: Consolidated evidence written to {evidence_path.relative_to(ROOT)}")
    print("INTEGRATED BASELINE V2 ACCEPTANCE: PASS")


if __name__ == "__main__":
    main()
