"""Persistent regression for management attention reporting."""

from copy import deepcopy
from datetime import date
import unittest

from management_attention import collect, references


class ManagementAttentionTests(unittest.TestCase):

    def setUp(self):

        self.asof = date(2030, 1, 1)

        self.data = {
            "wbs": [
                {
                    "id": "LIFE-M1",
                    "activity": "Foundation",
                    "status": "Blocked",
                    "schedule_note": "HOLD: Acceptance outstanding"
                },
                {
                    "id": "WBS-900.01",
                    "activity": "Foundation recovery",
                    "status": "Blocked",
                    "schedule_note": ""
                },
                {
                    "id": "WBS-900.02",
                    "activity": "Dependent instrumentation",
                    "status": "Planned",
                    "schedule_note": ""
                }
            ],
            "dependencies": [
                {
                    "id": "DEP-9000",
                    "predecessor": "WBS-900.01",
                    "successor": "WBS-900.02",
                    "required_date": "2030-01-14",
                    "resolution": (
                        "DEC-904. Recovery checkpoints "
                        "2030-01-04, 2030-01-08 and "
                        "2030-01-11."
                    )
                }
            ],
            "decisions": [
                {
                    "id": "DEC-901",
                    "approval_date": "2030-01-01",
                    "status": "Approved",
                    "description": "Independent execution",
                    "outcome": (
                        "Conditional GO for WBS-900.02."
                    ),
                    "rationale": "Independent scope only"
                },
                {
                    "id": "DEC-902",
                    "approval_date": "2030-01-01",
                    "status": "Approved",
                    "description": "Investigation deferral",
                    "outcome": "Defer ISS-900 investigation.",
                    "rationale": "External dependency"
                },
                {
                    "id": "DEC-903",
                    "approval_date": "2030-01-01",
                    "status": "Approved",
                    "description": "Independent investigation",
                    "outcome": "RCA-900 investigation remains open.",
                    "rationale": "Residual investigation"
                },
                {
                    "id": "DEC-904",
                    "approval_date": "2030-01-01",
                    "status": "Approved",
                    "description": "Recovery checkpoints",
                    "outcome": (
                        "January 4: Review patches. "
                        "January 8: Review recovery. "
                        "January 11: Review contingency."
                    ),
                    "rationale": "DEP-9000 remains outstanding"
                },
                {
                    "id": "DEC-905",
                    "approval_date": "2030-01-01",
                    "status": "Approved",
                    "description": "Security maintenance",
                    "outcome": "Parallel maintenance continues.",
                    "rationale": "Independent activity"
                }
            ]
        }

        self.engineering = [
            {
                "ID": "ISS-900",
                "Status": "Open",
                "Description": "RCA-900 investigation"
            }
        ]

    def result(self):
        return collect(
            self.data, self.engineering, self.asof
        )

    def controls(self):
        return {
            row[0] for row in self.result()["controls"]
        }

    def test_reference_extraction(self):

        self.assertEqual(
            references(
                "WBS-900.01 and WBS-900.02", "WBS"
            ),
            {"WBS-900.01", "WBS-900.02"}
        )

        self.assertEqual(
            references("ISS-900, ISS-901.", "ISS"),
            {"ISS-900", "ISS-901"}
        )

        self.assertEqual(
            references("RCA-900.", "RCA"),
            {"RCA-900"}
        )

        self.assertEqual(
            references("DEP-9000.", "DEP"),
            {"DEP-9000"}
        )

        self.assertEqual(
            references("XISS-900", "ISS"), set()
        )

    def test_active_controls(self):

        self.assertTrue({
            "LIFE-M1", "DEC-901", "DEC-902",
            "DEC-903", "DEC-905"
        } <= self.controls())

    def test_checkpoint_dates(self):

        self.assertEqual(
            [r[0] for r in self.result()["checkpoints"]],
            [
                "2030-01-04",
                "2030-01-08",
                "2030-01-11"
            ]
        )

    def test_dependency_exposure(self):

        self.assertEqual(
            self.result()["exposures"][0][:3],
            (
                "2030-01-14",
                "DEP-9000",
                "WBS-900.01 → WBS-900.02"
            )
        )

    def test_resolved_dependency(self):

        self.data["wbs"][1]["status"] = "Complete"

        self.assertEqual(
            self.result()["exposures"], []
        )

        self.assertEqual(
            self.result()["checkpoints"], []
        )

    def test_closed_investigation(self):

        self.engineering[0]["Status"] = "Closed"

        self.assertNotIn("DEC-902", self.controls())
        self.assertNotIn("DEC-903", self.controls())

    def test_withdrawn_authorization(self):

        self.data["decisions"][0]["status"] = "Withdrawn"

        self.assertNotIn("DEC-901", self.controls())

    def test_future_approval(self):

        self.data["decisions"][0]["approval_date"] = (
            "2030-01-02"
        )

        self.assertNotIn("DEC-901", self.controls())

    def test_completed_authorized_activity(self):

        self.data["wbs"][2]["status"] = "Complete"

        self.assertNotIn("DEC-901", self.controls())

    def test_checkpoint_due(self):

        self.asof = date(2030, 1, 8)

        timing = {
            row[0]: row[3]
            for row in self.result()["checkpoints"]
        }

        self.assertEqual(
            timing["2030-01-04"], "Review due"
        )

        self.assertEqual(
            timing["2030-01-08"], "Review due"
        )

        self.assertEqual(
            timing["2030-01-11"], "Upcoming"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
