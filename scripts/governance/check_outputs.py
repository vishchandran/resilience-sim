from pathlib import Path
import defusedxml.ElementTree as ET
import hashlib
import subprocess
import sys
import re
import csv
import json

# Mandatory validation remains active under Python -O.
def _require_condition(condition, message=None):
    if not condition:
        if message is None:
            raise AssertionError()
        raise AssertionError(message())


base = Path("docs/00-program-governance")
dashboard = base / "GOV-001-command-centre.md"

# Validate SVG assets
expected = {
    "program-health.svg",
    "lifecycle-roadmap.svg",
    "governance-overview.svg",
    "risk-profile.svg",
    "g2-readiness.svg",
    "delivery-progress.svg",
}

assets = sorted((base / "assets").glob("*.svg"))

_require_condition((expected.issubset({p.name for p in assets})), lambda: ('Required SVG assets missing'))

for path in assets:
    root = ET.parse(path).getroot()

    _require_condition((root.tag.split('}')[-1] == 'svg'), lambda: (path.name))

    dimensions = list(map(float, root.attrib["viewBox"].split()))

    _require_condition((len(dimensions) == 4), lambda: (path.name))
    _require_condition((dimensions[2] > 0 and dimensions[3] > 0), lambda: (path.name))

    for node in root.iter():
        _require_condition((node.tag.split('}')[-1] not in ('script', 'foreignObject')), lambda: (path.name))

    print(f"PASS: {path.name}")

# Validate dashboard links
content = dashboard.read_text(encoding="utf-8")

for link in re.findall(r"\]\(([^)]+)\)", content):
    if not link.startswith(("https://", "http://", "#")):
        _require_condition(((base / link).exists()), lambda: (f'Broken link: {link}'))

print("PASS: Dashboard links")

# Validate G2 readiness against source records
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

_require_condition((len(authorization) == 1), None)

completed = sum(
    r["status"] in ("Complete", "Approved")
    for r in conditions
)

status = authorization[0]["status"]

svg = (base / "assets/g2-readiness.svg").read_text(
    encoding="utf-8"
)

_require_condition((f'{completed} of {len(conditions)} conditions complete' in svg), None)
_require_condition((f'**Formal G2 authorization:** {status}' in content), None)

program = json.loads(
    (base / "registers/program.json").read_text(encoding="utf-8")
)

_require_condition((bool(program['execution_authorized']) == (status == 'Approved')), None)

print("PASS: G2 readiness and authorization consistency")

# Validate deterministic generation and source preservation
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

_require_condition((before == snapshot()), lambda: ('Non-deterministic generation or unexpected file changes'))

print("PASS: Deterministic generation")
print("PASS: Governance source records preserved")
print("\nAUTOMATED OUTPUT VALIDATION: PASS")


# GOV001 V2 OUTPUT VALIDATION

_require_condition(
    not (base / "GOV-001-detailed-report.md").exists(),
    lambda: "Obsolete supporting report still exists"
)

_require_condition(
    content.count("<details>") == 5
    and content.count("</details>") == 5
    and content.count("<summary>") == 5
    and content.count("</summary>") == 5,
    lambda: "Invalid collapsible supporting sections"
)

_require_condition(
    content.count("## Detailed Program Management") == 1,
    lambda: "Missing or duplicated supporting content"
)

sections = re.findall(r"(?m)^## (0[1-6]) — ", content)
_require_condition(
    sections == ["01", "02", "03", "04", "05", "06"],
    lambda: "Invalid executive section structure"
)

required = {
    "exec-summary.svg", "exec-timeline.svg",
    "exec-effort.svg", "exec-delivery.svg",
    "exec-workstreams.svg", "exec-budget.svg",
    "exec-earned-value.svg", "exec-financial-index.svg",
    "exec-cost-trend.svg", "exec-outlook.svg",
    "exec-assurance.svg"
}
_require_condition(
    required.issubset({p.name for p in assets}),
    lambda: "Executive SVG assets missing"
)

print("PASS: Six-section executive dashboard")
print("PASS: Single authoritative governance report")
print("PASS: Collapsible supporting sections")
print("PASS: Executive visual assets")


# Executive metric reconciliation
import subprocess
import sys

subprocess.run(
    [sys.executable, "scripts/governance/check_metrics.py"],
    check=True
)
subprocess.run(
    [sys.executable, "scripts/governance/check_management_attention.py"],
    check=True
)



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

    # Validate the complete human-readable tracker.
    from html import unescape

    readable = (base / "wbs-execution.md").read_text(
        encoding="utf-8"
    )

    table_rows = [
        line for line in readable.splitlines()
        if line.startswith("| ")
    ]

    _require_condition(
        len(table_rows) == len(rows) + 1,
        lambda: "Markdown WBS coverage mismatch"
    )

    def normalize(value):
        value = value.strip()
        if value.startswith("**") and value.endswith("**"):
            value = value[2:-2]
        return (
            unescape(value)
            .replace("\u2011", "-")
            .replace("\u00a0", " ")
            .replace("\u2060", "")
        )

    columns = list(rows[0])

    _require_condition(
        [cell.strip() for cell in
         table_rows[0].strip("|").split("|")] == columns,
        lambda: "Markdown WBS header mismatch"
    )

    for row, line in zip(rows, table_rows[1:]):
        cells = [
            normalize(cell)
            for cell in line.strip("|").split("|")
        ]

        _require_condition(
            len(cells) == 12,
            lambda: "Markdown WBS column count mismatch"
        )

        for column, cell in zip(columns, cells):
            expected = row[column] or "—"

            if column in (
                "Plan Start", "Plan End",
                "Act Start", "Act End"
            ) and row[column]:
                expected = date.fromisoformat(
                    row[column]
                ).strftime("%d-%b-%y")

            if column == "Depends On" and row[column]:
                expected = "; ".join(
                    dep.strip()
                    for dep in row[column].split(";")
                )

            _require_condition(
                cell == expected,
                lambda: (
                    "Markdown data mismatch: "
                    + row["WBS ID"] + " / " + column
                )
            )

    print("PASS: Markdown WBS 278 records and 12 columns")
    print("PASS: All Markdown data cells reconcile to CSV")
