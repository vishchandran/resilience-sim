"""Formal gate authorization and milestone evidence tests."""

import unittest
from datetime import date
from copy import deepcopy

from release_roadmap import (
    completed,
    milestone_status,
    engineering_milestone,
    authorized_milestone,
)

ASOF = date(2027, 2, 26)


def activity(
    status="Complete",
    actual_end="2027-02-26",
    actual_start="2027-02-25",
    activity_id="R1-G3",
):
    return {
        "id": activity_id,
        "phase": "Execution",
        "status": status,
        "actual_start": actual_start,
        "actual_end": actual_end,
        "baseline_end": "2027-02-26",
        "forecast_end": "2027-02-26",
        "schedule_note": "",
    }


def authorization(
    status="Approved",
    approval_date="2027-02-26",
    gate="R1-G3",
):
    return {
        "gate": gate,
        "record_type": "Authorization",
        "status": status,
        "approval_date": approval_date,
    }


class MilestoneAuthorizationTests(unittest.TestCase):

    def test_valid_completion(self):
        self.assertTrue(completed(activity(), ASOF))

    def test_future_completion(self):
        row = activity(actual_end="2027-02-27")

        self.assertFalse(completed(row, ASOF))
        self.assertEqual(
            milestone_status(row, ASOF), "Blocked"
        )

    def test_missing_completion_evidence(self):
        row = activity(actual_end="")

        self.assertFalse(completed(row, ASOF))
        self.assertEqual(
            milestone_status(row, ASOF), "Blocked"
        )

    def test_invalid_actual_date_order(self):
        row = activity(actual_start="2027-02-27")

        with self.assertRaises(ValueError):
            completed(row, ASOF)

    def test_valid_authorization(self):
        result = authorized_milestone(
            activity(), [authorization()], "R1-G3", ASOF
        )

        self.assertTrue(completed(result, ASOF))

    def test_pending_authorization(self):
        result = authorized_milestone(
            activity(),
            [authorization("Pending", "")],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(result["status"], "Blocked")
        self.assertEqual(result["actual_end"], "")

    def test_future_authorization(self):
        result = authorized_milestone(
            activity(),
            [authorization(approval_date="2027-02-27")],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(result["status"], "Blocked")

    def test_missing_approval_date(self):
        result = authorized_milestone(
            activity(),
            [authorization(approval_date="")],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(result["status"], "Blocked")

    def test_approval_without_execution_completion(self):
        row = activity("Planned", "", "")

        result = authorized_milestone(
            row, [authorization()], "R1-G3", ASOF
        )

        self.assertFalse(completed(result, ASOF))

    def test_future_actual_with_valid_approval(self):
        result = authorized_milestone(
            activity(actual_end="2027-02-27"),
            [authorization()],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(result["status"], "Blocked")

    def test_missing_authorization_record(self):
        with self.assertRaises(ValueError):
            authorized_milestone(
                activity(), [], "R1-G3", ASOF
            )

    def test_duplicate_authorization_record(self):
        with self.assertRaises(ValueError):
            authorized_milestone(
                activity(),
                [authorization(), authorization()],
                "R1-G3",
                ASOF,
            )

    def test_criterion_not_authorization(self):
        record = authorization()
        record["record_type"] = "Criterion"

        with self.assertRaises(ValueError):
            authorized_milestone(
                activity(), [record], "R1-G3", ASOF
            )

    def test_rejected_authorization(self):
        result = authorized_milestone(
            activity("Planned", "", ""),
            [authorization("Rejected", "")],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(result["status"], "Blocked")

    def test_later_approval_date_selected(self):
        result = authorized_milestone(
            activity(actual_end="2027-02-25"),
            [authorization()],
            "R1-G3",
            ASOF,
        )

        self.assertEqual(
            result["actual_end"], "2027-02-26"
        )

    def test_g4_authorization(self):
        result = authorized_milestone(
            activity(activity_id="LIFE-G4"),
            [authorization(gate="G4")],
            "G4",
            ASOF,
        )

        self.assertTrue(completed(result, ASOF))

    def test_engineering_future_actual(self):
        row = activity(
            activity_id="WBS-027.04",
            actual_end="2027-02-27",
        )

        result = engineering_milestone(
            [row], row, ASOF
        )

        self.assertEqual(result["status"], "Blocked")

    def test_source_immutability(self):
        row = activity()
        gates = [authorization()]
        before = deepcopy((row, gates))

        authorized_milestone(
            row, gates, "R1-G3", ASOF
        )

        self.assertEqual((row, gates), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
