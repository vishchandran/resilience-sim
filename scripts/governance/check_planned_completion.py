"""Regression coverage for time-phased planned effort."""

import csv
import json
import unittest
from decimal import Decimal
from pathlib import Path

from planned_completion import planned_effort


def row(id="A", parent="", start="2026-12-28",
        end="2027-01-01", effort="10"):
    return {
        "id": id,
        "parent_id": parent,
        "baseline_start": start,
        "baseline_end": end,
        "baseline_hours": effort,
    }


class PlannedCompletionTests(unittest.TestCase):

    def test_future_activity(self):
        self.assertEqual(
            planned_effort([row()], "2026-12-27"), 0
        )

    def test_first_working_day(self):
        self.assertEqual(
            planned_effort([row()], "2026-12-28"), 2
        )

    def test_partial_activity(self):
        self.assertEqual(
            planned_effort([row()], "2026-12-30"), 6
        )

    def test_baseline_end(self):
        self.assertEqual(
            planned_effort([row()], "2027-01-01"), 10
        )

    def test_overdue_activity(self):
        self.assertEqual(
            planned_effort([row()], "2027-01-04"), 10
        )

    def test_weekend_excluded(self):
        item = row(start="2026-12-31",
                   end="2027-01-05", effort="8")
        self.assertEqual(
            planned_effort([item], "2027-01-03"), 4
        )

    def test_same_day_activity(self):
        item = row(start="2026-12-28",
                   end="2026-12-28", effort="3")
        self.assertEqual(
            planned_effort([item], "2026-12-28"), 3
        )

    def test_parent_excluded(self):
        items = [
            row(id="P", effort="100"),
            row(id="A", parent="P", effort="10"),
        ]
        self.assertEqual(
            planned_effort(items, "2027-01-01"), 10
        )

    def test_zero_effort_milestone(self):
        self.assertEqual(
            planned_effort([row(effort="0")], "2027-01-01"), 0
        )

    def test_actual_status_independent(self):
        item = row()
        item["status"] = "Blocked"
        self.assertEqual(
            planned_effort([item], "2027-01-04"), 10
        )

    def test_invalid_date_order(self):
        item = row(start="2027-01-05",
                   end="2027-01-01")
        with self.assertRaises(ValueError):
            planned_effort([item], "2027-01-06")

    def test_negative_effort(self):
        with self.assertRaises(ValueError):
            planned_effort([row(effort="-1")], "2027-01-01")

    def test_fractional_precision(self):
        self.assertEqual(
            planned_effort([row(effort="1")], "2026-12-28"),
            Decimal("0.2")
        )

    def test_approved_checkpoint(self):
        reg = Path("docs/00-program-governance/registers")
        program = json.loads(
            (reg / "program.json").read_text()
        )

        with (reg / "wbs.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))

        if program["reporting_date"] != "2026-12-28":
            self.skipTest("Historical checkpoint not active")

        self.assertEqual(
            planned_effort(rows, "2026-12-28"),
            Decimal("82")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
