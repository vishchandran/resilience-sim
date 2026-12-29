"""Validate the compact GOV-001 output surface."""
from pathlib import Path
import re
from defusedxml import ElementTree as ET

base = Path("docs/00-program-governance")
report = (base / "GOV-001-command-centre.md").read_text(encoding="utf-8")
sections = re.findall(r"(?m)^## (0[1-6]) — ", report)
assert sections == ["01", "02", "03", "04", "05", "06"]
assert report.count("<details>") == 5
assert not (base / "wbs-execution.md").exists()
assert (base / "wbs-execution.csv").exists()
assert "wbs-execution.md" not in report
for link in re.findall(r"\]\(([^)]+)\)", report):
    if not link.startswith(("https://", "http://", "#")):
        assert (base / link).exists(), link
for name in ("exec-summary.svg", "exec-timeline.svg", "exec-effort.svg", "exec-budget.svg"):
    root = ET.parse(base / "assets" / name).getroot()
    assert root.tag.split("}")[-1] == "svg"
    assert "viewBox" in root.attrib
print("PASS: Compact six-section dashboard")
print("PASS: Five collapsed supporting sections")
print("PASS: CSV-only WBS presentation")
print("PASS: Dashboard links and SVG outputs")
