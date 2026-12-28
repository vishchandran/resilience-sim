from pathlib import Path
from datetime import date
import csv
import json
import sys
import math

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "docs/00-program-governance/registers"

REGISTERS = [
    "wbs", "risks", "assumptions", "issues",
    "dependencies", "decisions", "changes",
    "artifacts", "traceability", "stage-gates",
    "exceptions", "financial-projection", "baseline-v2-reconciliation"
]

def validate(verbose=True):
    errors = []
    warnings = []
    records = {}
    ids = {}

    # 1. Load program metadata
    try:
        program = json.loads(
            (BASE / "program.json").read_text(encoding="utf-8")
        )
        reporting_date = date.fromisoformat(
            program["reporting_date"]
        )

        if program["overall_rag"] not in (
            "GREEN", "AMBER", "RED"
        ):
            errors.append("Invalid program RAG")

    except Exception as exc:
        print(f"ERROR: Invalid program metadata: {exc}")
        return False

    # 2. Load and validate register structure
    for name in REGISTERS:
        path = BASE / f"{name}.csv"
        records[name] = []

        if not path.exists():
            errors.append(f"Missing register: {name}")
            continue

        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)

            if not reader.fieldnames or "id" not in reader.fieldnames:
                errors.append(f"{name}: Missing ID column")
                continue

            for row in reader:
                if None in row or any(v is None for v in row.values()):
                    errors.append(f"{name}: Malformed CSV row")
                    continue

                records[name].append(row)
                rid = row["id"].strip()

                if not rid:
                    errors.append(f"{name}: Empty ID")
                    continue

                if rid in ids:
                    errors.append(f"Duplicate ID: {rid}")

                ids[rid] = name

                # Validate all populated date fields
                for field, value in row.items():
                    if value and (
                        field.endswith("_date")
                        or field.endswith("_start")
                        or field.endswith("_end")
                    ):
                        try:
                            date.fromisoformat(value)
                        except ValueError:
                            errors.append(
                                f"{rid}: Invalid {field}"
                            )

                # Mandatory ownership
                if "owner" in row and not row["owner"]:
                    errors.append(f"{rid}: Missing owner")

                status = row.get("status", "").lower()

                # Closed records must retain resolution
                if status in ("closed", "resolved"):
                    if "resolution" in row and not row["resolution"]:
                        errors.append(
                            f"{rid}: Closed without resolution"
                        )

                # Overdue open records
                due = row.get("due_date", "")
                terminal = {
                    "closed", "resolved", "complete",
                    "completed", "approved", "implemented",
                    "validated", "conditional go"
                }

                if due and status not in terminal:
                    try:
                        if date.fromisoformat(due) < reporting_date:
                            warnings.append(f"{rid}: Overdue")
                    except ValueError:
                        pass

    # 3. Risk scoring
    for row in records["risks"]:
        rid = row["id"]

        for p, i, s in [
            ("probability", "impact", "inherent_score"),
            ("residual_probability", "residual_impact",
             "residual_score")
        ]:
            values = [row.get(k, "") for k in (p, i, s)]

            if not any(values):
                continue

            try:
                probability, impact, score = map(int, values)

                if not (
                    1 <= probability <= 5
                    and 1 <= impact <= 5
                ):
                    raise ValueError

                if score != probability * impact:
                    errors.append(f"{rid}: Incorrect risk score")

            except ValueError:
                errors.append(f"{rid}: Invalid risk scoring")

        if not row.get("inherent_score"):
            warnings.append(f"{rid}: Formal risk rating pending")

    # 4. WBS validation
    wbs = {r["id"]: r for r in records["wbs"]}
    hierarchy = {rid: [] for rid in wbs}
    dependency_graph = {rid: [] for rid in wbs}

    for rid, row in wbs.items():
        parent = row.get("parent_id", "")

        if parent:
            if parent not in wbs:
                errors.append(f"{rid}: Invalid parent {parent}")
            else:
                hierarchy[parent].append(rid)

        for field in [
            "baseline_hours", "remaining_hours", "actual_hours"
        ]:
            value = row.get(field, "")

            if value:
                try:
                    number = float(value)
                    if not math.isfinite(number) or number < 0:
                        raise ValueError
                except ValueError:
                    errors.append(f"{rid}: Invalid {field}")

        pct = row.get("completion_pct", "")

        if pct:
            try:
                number = float(pct)
                if not math.isfinite(number) or not 0 <= number <= 100:
                    raise ValueError
            except ValueError:
                errors.append(f"{rid}: Invalid completion percentage")

        for prefix in ("baseline", "forecast", "actual"):
            start = row.get(f"{prefix}_start", "")
            end = row.get(f"{prefix}_end", "")

            if start and end and start > end:
                errors.append(f"{rid}: Invalid {prefix} date sequence")

        # Completed records require actual delivery dates.
        if row.get("status") == "Complete":
            if not row.get("actual_start"):
                errors.append(f"{rid}: Complete but actual start missing")

            if not row.get("actual_end"):
                errors.append(f"{rid}: Complete but actual end missing")

            try:
                if float(row.get("completion_pct") or 0) != 100:
                    errors.append(
                        f"{rid}: Complete but completion is not 100%"
                    )
            except ValueError:
                errors.append(f"{rid}: Invalid completion percentage")

            try:
                if float(row.get("remaining_hours") or 0) != 0:
                    errors.append(
                        f"{rid}: Complete but remaining effort exists"
                    )
            except ValueError:
                errors.append(f"{rid}: Invalid remaining effort")

        if row.get("actual_end") and not row.get("actual_start"):
            errors.append(f"{rid}: Actual end exists without actual start")

        change = row.get("change_ref", "")

        if change and ids.get(change) != "changes":
            errors.append(f"{rid}: Invalid change reference")

    # 5. Delivery dependencies
    for row in records["dependencies"]:
        rid = row["id"]
        predecessor = row.get("predecessor", "")
        successor = row.get("successor", "")

        if predecessor not in wbs or successor not in wbs:
            errors.append(f"{rid}: Invalid WBS dependency")
        else:
            dependency_graph[predecessor].append(successor)

    # Detect circular relationships
    def check_cycles(graph, label):
        visited = set()
        active = set()

        def visit(node):
            if node in active:
                errors.append(f"{label}: Cycle involving {node}")
                return

            if node in visited:
                return

            active.add(node)

            for child in graph.get(node, []):
                visit(child)

            active.remove(node)
            visited.add(node)

        for node in graph:
            visit(node)

    check_cycles(hierarchy, "WBS hierarchy")
    check_cycles(dependency_graph, "Delivery dependencies")

    # 6. Artifact references
    for row in records["artifacts"]:
        path = row.get("path", "")

        if path and not (ROOT / path).is_file():
            errors.append(
                f"{row['id']}: Artifact path not found: {path}"
            )

    # 7. Traceability references
    for row in records["traceability"]:
        rid = row["id"]
        wbs_id = row.get("wbs_id", "")

        if wbs_id and any(
            ref.strip() not in wbs and ref.strip() != "GOV-TRACEABILITY"
            for ref in wbs_id.split(";")
        ):
            errors.append(f"{rid}: Invalid WBS reference")

        if not all(row.get(field) for field in [
            "business_objective",
            "requirement_id",
            "architecture_ref",
            "wbs_id",
            "test_id"
        ]):
            if not program.get("baseline_version") == "V2":
                warnings.append(f"{rid}: Incomplete traceability")

        if row.get("validation_status", "").lower() in (
            "passed", "validated"
        ) and not row.get("evidence_ref"):
            errors.append(f"{rid}: Validation evidence missing")

    # 8. Baseline readiness
    if not program.get("wbs_baselined"):
        warnings.append("WBS baseline pending — PLN-001")
    elif not wbs:
        errors.append("WBS marked baselined but contains no records")
    else:
        for rid, row in wbs.items():
            if not hierarchy[rid]:
                for field in [
                    "team", "baseline_start", "baseline_end",
                    "baseline_hours", "completion_pct"
                ]:
                    if not row.get(field):
                        errors.append(
                            f"{rid}: Baselined activity missing {field}"
                        )

    if not program.get("traceability_baselined"):
        warnings.append("Traceability baseline pending")
    elif not records["traceability"]:
        errors.append("Traceability marked baselined but empty")

    # 9. G2 readiness checks
    pending_g2 = [
        r for r in records["stage-gates"]
        if r["gate"] == "G2"
        and r.get("record_type") == "Acceptance condition"
        and r["status"] not in ("Complete", "Approved")
    ]

    if pending_g2:
        warnings.append(
            f"G2: {len(pending_g2)} conditions outstanding"
        )

    g2_conditions = [
        r for r in records["stage-gates"]
        if r["gate"] == "G2"
        and r.get("record_type") == "Acceptance condition"
    ]

    g2_authorizations = [
        r for r in records["stage-gates"]
        if r["gate"] == "G2"
        and r.get("record_type") == "Authorization"
    ]

    if len(g2_conditions) != 8:
        errors.append("Expected eight G2 acceptance conditions")

    if len(g2_authorizations) != 1:
        errors.append("Expected one G2 authorization record")

    g2_approved = (
        len(g2_authorizations) == 1
        and g2_authorizations[0]["status"] == "Approved"
    )

    if g2_approved:
        authorization = g2_authorizations[0]

        if not authorization.get("approval_date"):
            errors.append("G2 approval date missing")

        if not authorization.get("authority"):
            errors.append("G2 approval authority missing")

        if pending_g2:
            errors.append("G2 approved with outstanding conditions")

    if bool(program.get("execution_authorized")) != g2_approved:
        errors.append("Execution authorization and G2 decision mismatch")

    if program.get("execution_authorized"):
        if pending_g2:
            errors.append("Execution authorized with open G2 conditions")

        if not program.get("wbs_baselined"):
            errors.append("Execution authorized without WBS baseline")

        if not program.get("traceability_baselined"):
            errors.append(
                "Execution authorized without traceability baseline"
            )

        for row in records["exceptions"]:
            if row["id"] == "EXC-001" and row["status"] != "Closed":
                errors.append(
                    "Execution authorized with EXC-001 unresolved"
                )

    # 10. Validation report
    if verbose:
        print("\n=== GOV-001 VALIDATION REPORT ===\n")

        for name in REGISTERS:
            print(f"{name:18} {len(records[name]):>4} records")

        print(f"\nTotal records: {sum(map(len, records.values()))}")

        print(f"\nERRORS: {len(errors)}")
        for error in errors:
            print(f"  ERROR: {error}")

        print(f"\nWARNINGS: {len(warnings)}")
        for warning in warnings:
            print(f"  WARN: {warning}")

        print(
            "\nRESULT: PASS — Publication permitted"
            if not errors else
            "\nRESULT: FAIL — Publication blocked"
        )

        print(
            "G2 READINESS: Pending"
            if pending_g2 else
            "G2 CONDITIONS: Recorded as complete"
        )

    if verbose:
        print(
            "G2 AUTHORIZATION: Approved"
            if g2_approved else
            "G2 AUTHORIZATION: Pending"
        )

    return not errors


if __name__ == "__main__":
    sys.exit(0 if validate() else 1)
