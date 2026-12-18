"""Refresh issue deadlines from the authoritative WBS forecast."""
import csv
import re
from datetime import date
from pathlib import Path

FIELDS = ["ID", "GitHub issue ref", "Issue", "Description", "Priority",
          "Owner", "Status", "Target resolution date"]
CLOSED = {"closed", "resolved", "complete", "completed"}

def refresh(gov):
    path = gov / "engineering-issues-register.csv"
    with (gov / "registers/wbs.csv").open(encoding="utf-8", newline="") as f:
        wbs = {r["id"]: r for r in csv.DictReader(f)}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Invalid engineering issue register columns")
        rows = list(reader)
    ids, refs = set(), set()
    for row in rows:
        if None in row or any(not row.get(k) for k in FIELDS):
            raise ValueError("Incomplete issue record")
        if row["ID"] in ids or row["GitHub issue ref"] in refs:
            raise ValueError("Duplicate issue identifier or reference")
        ids.add(row["ID"])
        refs.add(row["GitHub issue ref"])
        if row["Status"].strip().lower() in CLOSED:
            continue
        match = re.fullmatch(r"(.+) — .+ \[([^\]]+)\]", row["Target resolution date"])
        if not match or match[2] not in wbs:
            raise ValueError("Invalid WBS reference: " + row["ID"])
        label, key = match.groups()
        forecast = date.fromisoformat(wbs[key]["forecast_end"])
        row["Target resolution date"] = f"{label} — {forecast:%b %d, %Y} [{key}]"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    return rows

if __name__ == "__main__":
    refresh(Path(__file__).resolve().parents[2] / "docs/00-program-governance")
