"""Reconcile compact executive metrics to authoritative registers."""
from pathlib import Path
import csv, json, re
from defusedxml import ElementTree as ET

gov = Path("docs/00-program-governance")
reg = gov / "registers"
program = json.loads((reg / "program.json").read_text())
def rows(name):
    with (reg / name).open(newline="") as f: return list(csv.DictReader(f))
wbs = rows("wbs.csv")
parents = {r["parent_id"] for r in wbs if r["parent_id"]}
leaves = [r for r in wbs if r["id"] not in parents]
baseline = sum(float(r["baseline_hours"] or 0) for r in leaves)
earned = sum(float(r["baseline_hours"] or 0) * float(r["completion_pct"] or 0) / 100 for r in leaves)
tasks = rows("daily-tasks.csv")
actual = sum(float(r["actual_hours"] or 0) for r in tasks)
remaining = sum(float(r["remaining_hours"] or 0) for r in leaves) + sum(float(r["remaining_hours"] or 0) for r in tasks if not r["wbs_id"].strip() and r["status"] != "Complete")
forecast = actual + remaining
assert baseline == 685.5 and remaining == 596.5 and round(forecast * 2) / 2 == 678.0
assert len(wbs) == 278 and len(leaves) == 244
text = " ".join("".join(e.itertext()) for e in ET.parse(gov / "assets/exec-effort.svg").iter() if e.tag.split("}")[-1] == "text")
for label in ("Approved baseline", "Forecast total", "Actual effort", "Remaining effort"):
    assert label in text
assert "685.5h" in text and "678.0h" in text and "81.5h" in text and "596.5h" in text
assert "GREEN" in " ".join("".join(e.itertext()) for e in ET.parse(gov / "assets/exec-summary.svg").iter() if e.tag.split("}")[-1] == "text")
print("PASS: V2 baseline and leaf-row reconciliation")
print("PASS: Four effort measures and presentation rounding")
print("PASS: GREEN health and executive metric integrity")
