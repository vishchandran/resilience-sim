from pathlib import Path
import xml.etree.ElementTree as ET
import hashlib
import subprocess
import sys
import re
import csv
import json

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

assert expected.issubset({p.name for p in assets}), (
    "Required SVG assets missing"
)

for path in assets:
    root = ET.parse(path).getroot()

    assert root.tag.split("}")[-1] == "svg", path.name

    dimensions = list(map(float, root.attrib["viewBox"].split()))

    assert len(dimensions) == 4, path.name
    assert dimensions[2] > 0 and dimensions[3] > 0, path.name

    for node in root.iter():
        assert node.tag.split("}")[-1] not in (
            "script", "foreignObject"
        ), path.name

    print(f"PASS: {path.name}")

# Validate dashboard links
content = dashboard.read_text(encoding="utf-8")

for link in re.findall(r"\]\(([^)]+)\)", content):
    if not link.startswith(("https://", "http://", "#")):
        assert (base / link).exists(), f"Broken link: {link}"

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

assert len(authorization) == 1

completed = sum(
    r["status"] in ("Complete", "Approved")
    for r in conditions
)

status = authorization[0]["status"]

svg = (base / "assets/g2-readiness.svg").read_text(
    encoding="utf-8"
)

assert f"{completed} of {len(conditions)} conditions complete" in svg
assert f"**Formal G2 authorization:** {status}" in content

program = json.loads(
    (base / "registers/program.json").read_text(encoding="utf-8")
)

assert bool(program["execution_authorized"]) == (
    status == "Approved"
)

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

assert before == snapshot(), (
    "Non-deterministic generation or unexpected file changes"
)

print("PASS: Deterministic generation")
print("PASS: Governance source records preserved")
print("\nAUTOMATED OUTPUT VALIDATION: PASS")
