import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

sys.path.insert(
    0,
    str(ROOT / "scripts/governance")
)

from engineering_issues import FIELDS, refresh
from governance_targets import validate_component_target


def prepare(governance, registrations):
    governance = Path(governance)

    register_path = (
        governance / "engineering-issues-register.csv"
    )

    with register_path.open(
        encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected register columns")

        existing = list(reader)

    ids = {row["ID"] for row in existing}
    refs = {row["Ref"] for row in existing}

    if len(ids) != len(existing):
        raise ValueError("Duplicate register identifiers")

    if len(refs) != len(existing):
        raise ValueError("Duplicate register references")

    for identifier in ids:
        if not re.fullmatch(r"ISS-\d{3,}", identifier):
            raise ValueError("Invalid register identifier")

    sequence = max(
        (int(value.split("-")[1]) for value in ids),
        default=0
    )

    added = []
    seen = set()

    for registration in sorted(
        registrations,
        key=lambda item: item["issue"]
    ):
        issue = registration["issue"]

        if type(issue) is not int or issue <= 0:
            raise ValueError("Invalid issue number")

        if registration["registrationStatus"] != \
                "PENDING_GOVERNANCE_APPROVAL":
            raise ValueError("Invalid registration status")

        if registration["publicationAuthorized"] is not False:
            raise ValueError("Publication cannot be authorized")

        if registration["issueClosureAuthorized"] is not False:
            raise ValueError("Closure cannot be authorized")

        if not re.fullmatch(
            r"[a-f0-9]{64}",
            registration["fingerprint"]
        ):
            raise ValueError("Invalid fingerprint")

        if issue in seen:
            raise ValueError("Duplicate registration")

        seen.add(issue)

        reference = (
            "https://github.com/vishchandran/"
            f"resilience-sim/issues/{issue}"
        )

        row = dict(registration["registerEntry"])

        if set(row) != set(FIELDS):
            raise ValueError("Unexpected registration fields")

        if row["Ref"] != reference:
            raise ValueError("Issue reference mismatch")

        if reference in refs:
            continue

        if row["Priority"] not in {
            "Critical", "High", "Medium", "Low",
            "CRITICAL", "HIGH", "MEDIUM", "LOW"
        }:
            raise ValueError("Invalid priority")

        if row["Status"] != "Remediation pending":
            raise ValueError("Unexpected registration status")

        # Parallel maintenance requires a separate approved
        # classification policy; it is not an automatic fallback.
        if row["Target"] == "Parallel maintenance":
            raise ValueError("Maintenance classification requires approval")

        configuration = json.loads(
            (
                ROOT / "config/security/registration-targets.json"
            ).read_text(encoding="utf-8")
        )

        if configuration.get("schema_version") != 1:
            raise ValueError("Invalid target configuration")

        if configuration.get("repository") != \
                "vishchandran/resilience-sim":
            raise ValueError("Invalid target repository")

        validate_component_target(
            governance,
            row["Target"],
            registration.get("affectedImages"),
            configuration["associations"]
        )

        sequence += 1
        row["ID"] = f"ISS-{sequence:03d}"

        if any(
            not isinstance(row[field], str)
            or not row[field].strip()
            for field in FIELDS
        ):
            raise ValueError("Incomplete registration")

        added.append(row)
        refs.add(reference)

    if not added:
        return {
            "schema_version": 1,
            "existing": len(existing),
            "added": 0,
            "rows": [],
            "governanceApprovalRequired": True,
            "mergeAuthorized": False
        }

    with register_path.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
            quoting=csv.QUOTE_ALL,
            lineterminator="\n"
        )

        writer.writeheader()
        writer.writerows(existing + added)

    generated = refresh(governance)

    if generated[:len(existing)] != existing:
        raise ValueError(
            "Existing register records changed"
        )

    return {
        "schema_version": 1,
        "existing": len(existing),
        "added": len(added),
        "rows": generated[len(existing):],
        "governanceApprovalRequired": True,
        "mergeAuthorized": False
    }


if __name__ == "__main__":
    governance = Path(sys.argv[1])
    registrations = json.loads(
        Path(sys.argv[2]).read_text(encoding="utf-8")
    )

    print(json.dumps(
        prepare(governance, registrations),
        indent=2
    ))
