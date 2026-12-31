"""Mandatory GOV-001 output assurance."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from defusedxml import ElementTree as ET


def _require_condition(condition, message=None):
    if not condition:
        raise AssertionError(
            message() if callable(message) else message
        )


base = Path("docs/00-program-governance")
dashboard = base / "GOV-001-command-centre.md"
content = dashboard.read_text(encoding="utf-8")
program = json.loads(
    (base / "registers/program.json").read_text()
)

# Approved presentation boundary.
expected_sections = [
    "01 — Executive Status",
    "02 — Release Delivery Roadmap & Milestones",
    "03 — Delivery & Effort Performance",
    "04 — Financial Performance",
    "05 — Management Attention",
    "06 — Supporting Governance Records",
]

headings = re.findall(r"(?m)^## (.+)$", content)

expected_subtitle = "GOV-001 — Executive Command Centre V2"

_require_condition(
    headings == [expected_subtitle] + expected_sections,
    "Unapproved dashboard section"
)

expected_prefix = (
    "# Enterprise Resilience Simulation Program\n"
    "## GOV-001 — Executive Command Centre V2\n\n"
)

first_section = content.index("## 01 — Executive Status")

# SEC-004 executive recognition must be generated from the open ISS-018 source.
with (base / "engineering-issues-register.csv").open(
    encoding="utf-8", newline=""
) as f:
    engineering_issues = list(csv.DictReader(f))

sec004 = [r for r in engineering_issues if r["ID"] == "ISS-018"]
_require_condition(len(sec004) == 1, "ISS-018 source record missing or duplicated")
_require_condition(
    sec004[0]["Status"].strip().lower() not in {
        "closed", "resolved", "complete", "completed", "cancelled", "withdrawn"
    }
    and "SEC-004 self-managed qualification accepted" in sec004[0]["Description"],
    "SEC-004 qualification source or open disposition missing"
)
for required in (
    "Significant engineering achievement — SEC-004 self-managed image qualification",
    "206 original vulnerability findings",
    "123 HIGH-severity findings",
    "ISS-018 remains OPEN and LIFE-M1 remains on HOLD",
    "Image publication and deployment remain unauthorized",
):
    _require_condition(required in content, "Missing SEC-004 executive statement: " + required)
print("PASS: SEC-004 achievement generated from open ISS-018 source")

_require_condition(
    content[:first_section] == expected_prefix,
    "Unapproved introductory content"
)

_require_condition(
    re.findall(r"(?m)^# (.+)$", content)
    == ["Enterprise Resilience Simulation Program"],
    "Unapproved report title"
)

expected_groups = [
    "Risks & Assumptions",
    "Issues & Dependencies",
    "Decisions, Changes & Exceptions",
    "Baseline Reconciliation & Methodology",
    "Requirements Traceability & Acceptance",
]

support = content.split(
    "## 06 — Supporting Governance Records", 1
)[1]

_require_condition(
    content.count("<details>") == 5
    and content.count("</details>") == 5
    and content.count("<summary>") == 5
    and content.count("</summary>") == 5,
    "Invalid supporting section structure"
)

groups = re.findall(
    r"<summary>(.*?)</summary>", support, re.S
)

groups = [
    re.sub(r"</?[^>]+>", "", group).strip()
    for group in groups
]

_require_condition(
    groups == expected_groups,
    "Unapproved supporting subsection"
)

_require_condition(
    support.rstrip().endswith("</details>"),
    "Unapproved content after supporting records"
)

outside = re.sub(
    r"<details>.*?</details>", "", support, flags=re.S
)

_require_condition(
    not outside.strip(),
    "Unapproved standalone supporting commentary"
)

_require_condition(
    "<details open" not in content,
    "Supporting sections must remain collapsed"
)

_require_condition(
    not (base / "wbs-execution.md").exists(),
    "Obsolete WBS Markdown exists"
)

_require_condition(
    not (base / "GOV-001-detailed-report.md").exists(),
    "Obsolete governance report exists"
)

_require_condition(
    "wbs-execution.md" not in content,
    "Obsolete WBS link"
)

expected_images = [
    "assets/exec-summary.svg",
    "assets/exec-timeline.svg",
    "assets/exec-effort.svg",
    "assets/exec-budget.svg",
]

images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", content)

_require_condition(
    images == expected_images,
    "Unapproved executive visual"
)

print("PASS: Approved six-section presentation boundary")
print("PASS: Five approved collapsed supporting sections")
print("PASS: No additional executive charts or footer")

# Supporting register coverage.
expected_links = {
    "registers/risks.csv",
    "registers/assumptions.csv",
    "registers/issues.csv",
    "engineering-issues-register.csv",
    "engineering-issues-register.md",
    "registers/dependencies.csv",
    "registers/decisions.csv",
    "registers/changes.csv",
    "registers/exceptions.csv",
    "Baseline-V2-final-publication-record.md",
    "Baseline-V2-publication-approval-package.md",
    "baselines/v2/Baseline-V2-WBS-monthly-releases.csv",
    "registers/baseline-v2-reconciliation.csv",
    "registers/financial-baseline.csv",
    "registers/financial-projection.csv",
    "registers/cost-tracker.csv",
    "registers/contingency.csv",
    "registers/daily-tasks.csv",
    "registers/daily-capacity.csv",
    "registers/machine-workload.csv",
    "registers/planned-checks.csv",
    "registers/program.json",
    "registers/traceability.csv",
    "baselines/v2/Baseline-V2-traceability-final.csv",
    "registers/stage-gates.csv",
    "registers/artifacts.csv",
    "wbs-execution.csv",
}

links = re.findall(r"\]\(([^)]+)\)", support)

_require_condition(
    set(links) == expected_links
    and len(links) == len(expected_links),
    "Supporting link coverage or duplication"
)

for link in re.findall(r"\]\(([^)]+)\)", content):
    _require_condition(
        (base / link).is_file(),
        f"Invalid dashboard destination: {link}"
    )

print("PASS: 27 unique supporting destinations")

# Restore SVG safety and dimensions.
required_assets = {
    "program-health.svg",
    "lifecycle-roadmap.svg",
    "governance-overview.svg",
    "risk-profile.svg",
    "g2-readiness.svg",
    "delivery-progress.svg",
    "cost-burndown.svg",
    "integrated-schedule.svg",
    "exec-summary.svg",
    "exec-timeline.svg",
    "exec-effort.svg",
    "exec-budget.svg",
}

assets = sorted((base / "assets").glob("*.svg"))

_require_condition(
    required_assets.issubset({p.name for p in assets}),
    "Missing required SVG asset"
)

for path in assets:
    root = ET.parse(path).getroot()

    _require_condition(
        root.tag.split("}")[-1] == "svg",
        path.name
    )

    dimensions = list(
        map(float, root.attrib["viewBox"].split())
    )

    _require_condition(
        len(dimensions) == 4
        and all(math.isfinite(v) for v in dimensions)
        and dimensions[2] > 0
        and dimensions[3] > 0,
        f"Invalid SVG dimensions: {path.name}"
    )

    for node in root.iter():
        _require_condition(
            node.tag.split("}")[-1]
            not in {"script", "foreignObject"},
            f"Unsafe SVG element: {path.name}"
        )

        _require_condition(
            not any(
                key.lower().startswith("on")
                for key in node.attrib
            ),
            f"Unsafe SVG event: {path.name}"
        )

print(f"PASS: {len(assets)} SVG safety and dimension checks")

# Restore G2 assurance without adding dashboard content.
with (base / "registers/stage-gates.csv").open(
    encoding="utf-8", newline=""
) as f:
    gates = list(csv.DictReader(f))

conditions = [
    r for r in gates
    if r["gate"] == "G2"
    and r["record_type"] == "Acceptance condition"
]

authorization = [
    r for r in gates
    if r["gate"] == "G2"
    and r["record_type"] == "Authorization"
]

_require_condition(
    len(authorization) == 1,
    "Invalid G2 authorization coverage"
)

completed = sum(
    r["status"] in ("Complete", "Approved")
    for r in conditions
)

status = authorization[0]["status"]

svg = (base / "assets/g2-readiness.svg").read_text()

_require_condition(
    f"{completed} of {len(conditions)} conditions complete"
    in svg,
    "G2 readiness visual mismatch"
)

_require_condition(
    bool(program["execution_authorized"])
    == (status == "Approved"),
    "G2 authorization mismatch"
)

print("PASS: G2 source authorization consistency")

# V2 WBS presentation regression.
if program.get("baseline_version") == "V2":
    from collections import defaultdict
    from datetime import date
    from decimal import Decimal, ROUND_HALF_UP

    with (base / "registers/wbs.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        canonical = list(csv.DictReader(f))

    with (
        base / "baselines/v2/Baseline-V2-WBS-monthly-releases.csv"
    ).open(encoding="utf-8-sig", newline="") as f:
        approved = {
            r["WBS ID"]: r["WS/Rlse"]
            for r in csv.DictReader(f)
        }

    with (base / "wbs-execution.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        _require_condition(
            reader.fieldnames == [
                "WBS ID", "WS/Rlse", "Status", "Activity",
                "Plan Start", "Plan End",
                "Act Start", "Act End",
                "Plan (h)", "Actual (h)",
                "Buffer (h)", "Depends On"
            ],
            lambda: "Incorrect WBS presentation columns"
        )

    source = {r["id"]: r for r in canonical}
    actual = {r["WBS ID"]: r for r in rows}

    _require_condition(
        len(rows) == len(actual) == len(canonical)
        and set(actual) == set(source) == set(approved),
        lambda: "WBS presentation coverage mismatch"
    )

    children = defaultdict(list)
    roots = []

    for r in canonical:
        if r["parent_id"]:
            children[r["parent_id"]].append(r["id"])
        else:
            roots.append(r["id"])

    def subtree(identifier):
        yield identifier
        for child in children[identifier]:
            yield from subtree(child)

    expected_order = [
        identifier for root in roots
        for identifier in subtree(root)
    ]

    _require_condition(
        [r["WBS ID"] for r in rows] == expected_order,
        lambda: "Parent-child ordering mismatch"
    )

    for identifier, row in actual.items():
        expected = approved[identifier]
        original = source[identifier]

        if children[identifier]:
            releases = sorted({
                release
                for child in subtree(identifier)
                for release in re.findall(
                    r"R[123]", approved[child]
                )
            })
            if releases and original["workstream"].startswith("WS"):
                expected = (
                    original["workstream"]
                    + "/" + "+".join(releases)
                )

        if identifier == "LIFE-G4" and not expected:
            expected = "Program-wide"

        _require_condition(
            row["WS/Rlse"] == expected and bool(expected),
            lambda: "Release mismatch: " + identifier
        )

        for column, key in (
            ("Activity", "activity"),
            ("Plan Start", "baseline_start"),
            ("Plan End", "baseline_end"),
            ("Depends On", "predecessors")
        ):
            _require_condition(
                row[column] == original[key],
                lambda: "Source mismatch: " + identifier
            )

        if not children[identifier]:
            for column, key in (
                ("Status", "status"),
                ("Act Start", "actual_start"),
                ("Act End", "actual_end")
            ):
                _require_condition(
                    row[column] == original[key],
                    lambda: "Execution mismatch: " + identifier
                )

        for column in (
            "Plan (h)", "Actual (h)",
            "Buffer (h)"
        ):
            _require_condition(
                not row[column]
                or bool(re.fullmatch(r"-?\d+\.\d", row[column])),
                lambda: "Effort precision mismatch: " + identifier
            )

    print("PASS: WBS coverage and release attribution")
    print("PASS: Parent-child grouping")
    print("PASS: Source dates and dependencies preserved")
    print("PASS: Execution status preserved")
    print("PASS: One-decimal effort presentation")
    print("PASS: Complete 12-column WBS CSV")



# Determinism and source preservation.
def snapshot():
    return {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in base.rglob("*")
        if p.is_file()
    }


before = snapshot()

subprocess.run(
    [sys.executable, "scripts/governance/generate.py"],
    check=True
)

_require_condition(
    before == snapshot(),
    "Non-deterministic generation or source mutation"
)

print("PASS: Deterministic generation")
print("PASS: Governance source records preserved")

# Existing hosted CI entry point executes these controls.
for script in (
    "check_metrics.py",
    "check_management_attention.py",
    "check_planned_completion.py",
    "check_financial_performance.py",
    "check_release_lifecycle.py",
    "check_engineering_milestones.py",
    "check_milestone_authorization.py",
    "check_decision_authority.py",
    "check_blocker_selection.py",
    "check_effort_performance.py",
    "check_contingency_control.py",
):
    subprocess.run(
        [sys.executable, "scripts/governance/" + script],
        check=True
    )

print("PASS: Independent validation entry points")
print("AUTOMATED OUTPUT VALIDATION: PASS")
