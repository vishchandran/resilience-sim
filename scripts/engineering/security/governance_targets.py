"""Read authoritative governance targets without granting authorization."""

import csv
import re
from datetime import date
from pathlib import Path


def read_records(path, required):
    with Path(path).open(
        encoding="utf-8", newline=""
    ) as stream:
        reader = csv.DictReader(stream)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Unexpected governance schema")
        return list(reader)


def valid_date(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Noncanonical governance date")
    return parsed


def display_date(value):
    parsed = valid_date(value)
    months = (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    )
    return (
        f"{months[parsed.month - 1]} "
        f"{parsed.day:02d}, {parsed.year}"
    )


def load_targets(governance):
    root = Path(governance)

    wbs = read_records(
        root / "registers/wbs.csv",
        {"id", "activity", "forecast_end", "status"}
    )

    gates = read_records(
        root / "registers/stage-gates.csv",
        {
            "id", "gate", "record_type",
            "due_date", "status"
        }
    )

    records = {}
    for row in wbs:
        identifier = row["id"]

        if not identifier or identifier in records:
            raise ValueError("Missing or duplicate WBS identifier")

        records[identifier] = row

    gate_ids = set()
    targets = {}

    for row in gates:
        identifier = row["id"]

        if not identifier or identifier in gate_ids:
            raise ValueError("Missing or duplicate gate identifier")

        gate_ids.add(identifier)

        if row["record_type"] != "Authorization":
            continue

        gate = row["gate"]

        if not re.fullmatch(r"R[1-9]\d*-G3", gate):
            continue

        if gate in targets:
            raise ValueError("Duplicate release authorization")

        if gate not in records:
            raise ValueError("Release gate missing from WBS")

        forecast = records[gate]["forecast_end"]
        valid_date(forecast)
        valid_date(row["due_date"])

        if forecast != row["due_date"]:
            raise ValueError("Release gate date mismatch")

        targets[gate] = {
            "id": gate,
            "kind": "release_gate",
            "date": forecast,
            "activity": records[gate]["activity"],
            "status": row["status"],
            "target": (
                f"Before release authorization — "
                f"{display_date(forecast)} [{gate}]"
            )
        }

    if not targets:
        raise ValueError("No active release authorization gates")

    for identifier, row in records.items():
        if not re.fullmatch(
            r"WBS-\d+(?:\.\d+)+|LIFE-M1",
            identifier
        ):
            continue

        if not row["forecast_end"]:
            continue

        forecast = row["forecast_end"]
        valid_date(forecast)

        targets[identifier] = {
            "id": identifier,
            "kind": "activity_acceptance",
            "date": forecast,
            "activity": row["activity"],
            "status": row["status"],
            "target": (
                f"Before acceptance — "
                f"{display_date(forecast)} [{identifier}]"
            )
        }

    return targets


def validate_target(governance, target):
    if not isinstance(target, str):
        raise ValueError("Invalid target type")

    if target == "Parallel maintenance":
        raise ValueError(
            "Maintenance classification requires approval"
        )

    catalogue = load_targets(governance)

    matches = [
        item for item in catalogue.values()
        if item["target"] == target
    ]

    if len(matches) != 1:
        raise ValueError("Unknown or stale governance target")

    status = matches[0]["status"].strip().lower()

    if not status:
        raise ValueError("Unknown governance target status")

    if status in {
        "complete", "completed", "approved", "closed"
    }:
        raise ValueError(
            "Completed milestone requires owner review"
        )

    return target


def validate_component_target(
    governance, target, images, associations
):
    validate_target(governance, target)

    if not isinstance(images, list) or not images:
        raise ValueError("Missing affected image identities")

    if any(
        not isinstance(image, str) or not image.strip()
        for image in images
    ):
        raise ValueError("Invalid affected image identity")

    if len(set(images)) != len(images):
        raise ValueError("Duplicate affected image identity")

    if not isinstance(associations, list):
        raise ValueError("Invalid component associations")

    catalogue = load_targets(governance)
    eligible = {}

    for image in images:
        matches = [
            mapping for mapping in associations
            if mapping.get("image") == image
        ]

        if len(matches) != 1:
            raise ValueError("Unmapped or ambiguous image")

        mapping = matches[0]

        if mapping.get("approved") is not True:
            raise ValueError("Unapproved image mapping")

        if mapping.get("productionExposure") is not False:
            raise ValueError("Production exposure requires review")

        identifiers = mapping.get("targetIds")

        if not isinstance(identifiers, list) or not identifiers:
            raise ValueError("Missing component target mapping")

        for identifier in identifiers:
            if identifier not in catalogue:
                raise ValueError("Unknown component target")

            candidate = catalogue[identifier]

            validate_target(
                governance, candidate["target"]
            )

            eligible[identifier] = candidate

    expected = min(
        eligible.values(),
        key=lambda item: (item["date"], item["id"])
    )

    if target != expected["target"]:
        raise ValueError(
            "Target does not match approved component eligibility"
        )

    return expected["target"]
