"""Decision authority lifecycle regression."""

import unittest
from datetime import date
from copy import deepcopy

from decision_authority import effective_decision

ASOF = date(2026, 12, 28)


def decision(
    identifier="DEC-034",
    status="Approved",
    approval="2026-12-27",
    outcome="Conditional authorization",
):
    return {
        "id": identifier,
        "status": status,
        "approval_date": approval,
        "description": "",
        "outcome": outcome,
    }


class DecisionAuthorityTests(unittest.TestCase):

    def test_approved(self):
        row = decision()
        self.assertEqual(
            effective_decision([row], "DEC-034", ASOF),
            row,
        )

    def test_missing(self):
        self.assertIsNone(
            effective_decision([], "DEC-034", ASOF)
        )

    def test_withdrawn(self):
        self.assertIsNone(effective_decision(
            [decision(status="Withdrawn")],
            "DEC-034", ASOF
        ))

    def test_superseded_status(self):
        self.assertIsNone(effective_decision(
            [decision(status="Superseded")],
            "DEC-034", ASOF
        ))

    def test_pending(self):
        self.assertIsNone(effective_decision(
            [decision(status="Pending")],
            "DEC-034", ASOF
        ))

    def test_future_approval(self):
        self.assertIsNone(effective_decision(
            [decision(approval="2026-12-29")],
            "DEC-034", ASOF
        ))

    def test_missing_approval(self):
        self.assertIsNone(effective_decision(
            [decision(approval="")],
            "DEC-034", ASOF
        ))

    def test_explicit_supersession(self):
        rows = [
            decision(),
            decision(
                "DEC-041",
                approval="2026-12-28",
                outcome="Supersedes DEC-034",
            ),
        ]

        self.assertIsNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_explicit_revocation(self):
        rows = [
            decision(),
            decision(
                "DEC-041",
                outcome="Revokes DEC-034",
            ),
        ]

        self.assertIsNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_future_supersession(self):
        rows = [
            decision(),
            decision(
                "DEC-041",
                approval="2026-12-29",
                outcome="Supersedes DEC-034",
            ),
        ]

        self.assertIsNotNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_pending_supersession(self):
        rows = [
            decision(),
            decision(
                "DEC-041",
                status="Pending",
                outcome="Supersedes DEC-034",
            ),
        ]

        self.assertIsNotNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_unrelated_reference(self):
        rows = [
            decision(),
            decision(
                "DEC-041",
                outcome="Continue controls under DEC-034",
            ),
        ]

        self.assertIsNotNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_older_decision(self):
        rows = [
            decision(),
            decision(
                "DEC-033",
                approval="2026-12-26",
                outcome="Supersedes DEC-034",
            ),
        ]

        self.assertIsNotNone(
            effective_decision(rows, "DEC-034", ASOF)
        )

    def test_duplicate_authority(self):
        with self.assertRaises(ValueError):
            effective_decision(
                [decision(), decision()],
                "DEC-034", ASOF
            )

    def test_source_immutability(self):
        rows = [decision()]
        before = deepcopy(rows)

        effective_decision(rows, "DEC-034", ASOF)

        self.assertEqual(rows, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
