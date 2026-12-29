"""Read V2 registration context without authorizing mutations."""

import csv
import json
from pathlib import Path

from governance_targets import load_targets


ROOT = Path("docs/00-program-governance")
CONFIG = Path("config/security/registration-targets.json")

FIELDS = [
    "ID", "Ref", "Issue", "Description",
    "Priority", "Owner", "Status", "Target"
]


def read_context(governance, configuration):
    governance = Path(governance)

    with (
        governance / "engineering-issues-register.csv"
    ).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)

        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected register schema")

        register = list(reader)

    for field in ("ID", "Ref"):
        values = [row[field] for row in register]

        if any(not value for value in values):
            raise ValueError("Missing register identity")

        if len(set(values)) != len(values):
            raise ValueError("Duplicate register identity")

    catalogue = load_targets(governance)

    config = json.loads(
        Path(configuration).read_text(encoding="utf-8")
    )

    if config.get("schema_version") != 1:
        raise ValueError("Invalid target configuration schema")

    if config.get("repository") != \
            "vishchandran/resilience-sim":
        raise ValueError("Invalid target repository")

    associations = config.get("associations")

    if not isinstance(associations, list):
        raise ValueError("Invalid target associations")

    seen = set()

    for mapping in associations:
        image = mapping.get("image")

        if not isinstance(image, str) or not image.strip():
            raise ValueError("Invalid image association")

        if image in seen:
            raise ValueError("Duplicate image association")

        seen.add(image)

        if mapping.get("approved") is not True:
            raise ValueError("Unapproved image association")

        if type(mapping.get("productionExposure")) is not bool:
            raise ValueError("Unknown production exposure")

        identifiers = mapping.get("targetIds")

        if not isinstance(identifiers, list) or not identifiers:
            raise ValueError("Missing target identifiers")

        if any(
            not isinstance(identifier, str)
            or identifier not in catalogue
            for identifier in identifiers
        ):
            raise ValueError("Unknown governance association")

        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Duplicate target association")

    return {
        "schema_version": 2,
        "register": register,
        "catalogue": catalogue,
        "associations": associations,
        "governanceApprovalRequired": True,
        "writeAuthorized": False,
        "publicationAuthorized": False,
        "deploymentAuthorized": False,
        "issueClosureAuthorized": False
    }


if __name__ == "__main__":
    print(json.dumps(read_context(ROOT, CONFIG)))
