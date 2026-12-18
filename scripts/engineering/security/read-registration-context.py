import csv
import json
from datetime import date
from pathlib import Path

ROOT = Path("docs/00-program-governance")

with (ROOT / "engineering-issues-register.csv").open(
    encoding="utf-8", newline=""
) as file:
    reader = csv.DictReader(file)

    assert reader.fieldnames == [
        "ID", "Ref", "Issue", "Description",
        "Priority", "Owner", "Status", "Target"
    ]

    register = list(reader)

with (ROOT / "registers/wbs.csv").open(
    encoding="utf-8", newline=""
) as file:
    rows = list(csv.DictReader(file))

gates = [
    row for row in rows
    if row["id"] == "LIFE-G3"
]

assert len(gates) == 1

target_date = date.fromisoformat(
    gates[0]["forecast_end"]
)

target = (
    f"Before Pre-Prod — "
    f"{target_date.strftime('%b')} "
    f"{target_date.day}, "
    f"{target_date.year} [LIFE-G3]"
)

assert len({row["ID"] for row in register}) == len(register)
assert len({row["Ref"] for row in register}) == len(register)

print(json.dumps({
    "schema_version": 1,
    "register": register,
    "target": target,
    "governanceApprovalRequired": True,
    "writeAuthorized": False
}))
