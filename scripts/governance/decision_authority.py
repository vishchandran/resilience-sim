"""Reporting-date-aware decision authority controls."""

import re
from datetime import date


def effective_decision(decisions, decision_id, asof):
    """Return an approved decision unless explicitly superseded."""

    matches = [
        row for row in decisions
        if row["id"] == decision_id
    ]

    if len(matches) > 1:
        raise ValueError(
            f"Duplicate decision authority: {decision_id}"
        )

    if not matches:
        return None

    decision = matches[0]

    if decision.get("status", "").strip().lower() != "approved":
        return None

    approval = decision.get("approval_date")

    if not approval or date.fromisoformat(approval) > asof:
        return None

    reference = re.escape(decision_id)

    supersession = re.compile(
        r"\b(?:supersedes?|revokes?|withdraws?|"
        r"rescinds?|replaces?)\s+"
        + reference
        + r"(?![\w-])",
        re.IGNORECASE,
    )

    for row in decisions:
        if row["id"] == decision_id:
            continue

        if row.get("status", "").strip().lower() != "approved":
            continue

        day = row.get("approval_date")

        if not day:
            continue

        if not (
            date.fromisoformat(approval)
            <= date.fromisoformat(day)
            <= asof
        ):
            continue

        statement = " ".join(
            row.get(field, "")
            for field in ("description", "outcome")
        )

        if supersession.search(statement):
            return None

    return decision
