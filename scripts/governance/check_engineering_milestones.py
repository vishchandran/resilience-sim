"""Engineering scope and milestone regression tests."""

import unittest
from datetime import date
from copy import deepcopy

from release_roadmap import (
    engineering_scope,
    engineering_milestone,
    milestone_status,
    selected_date,
)

ASOF = date(2027, 1, 1)


def activity(
    activity_id="WBS-027.04",
    phase="Execution",
    status="Planned",
    baseline_end="2027-01-28",
    forecast_end="2027-01-28",
    actual_start="",
    actual_end="",
    schedule_note="",
):
    return {
        "id": activity_id,
        "phase": phase,
        "status": status,
        "baseline_end": baseline_end,
        "forecast_end": forecast_end,
        "actual_start": actual_start,
        "actual_end": actual_end,
        "schedule_note": schedule_note,
    }


class EngineeringMilestoneTests(unittest.TestCase):

    def test_boundary_included(self):
        boundary = activity()

        self.assertEqual(
            engineering_scope([boundary], boundary),
            [boundary],
        )

    def test_later_engineering_activity_included(self):
        boundary = activity()

        later = activity(
            "WBS-025.01",
            baseline_end="2027-02-01",
            forecast_end="2027-02-01",
        )

        self.assertIn(
            later,
            engineering_scope([boundary, later], boundary),
        )

    def test_early_integration_excluded(self):
        boundary = activity()

        integration = activity(
            "WBS-028.01",
            baseline_end="2027-01-15",
        )

        self.assertNotIn(
            integration,
            engineering_scope(
                [boundary, integration], boundary
            ),
        )

    def test_documentation_excluded(self):
        boundary = activity()
        document = activity("R1-DOC-138")

        self.assertNotIn(
            document,
            engineering_scope(
                [boundary, document], boundary
            ),
        )

    def test_other_phase_excluded(self):
        boundary = activity()
        other = activity(
            "WBS-026.01", phase="Planning"
        )

        self.assertNotIn(
            other,
            engineering_scope([boundary, other], boundary),
        )

    def test_missing_boundary_rejected(self):
        with self.assertRaises(ValueError):
            engineering_scope([], activity())

    def test_planned_milestone(self):
        boundary = activity()

        self.assertEqual(
            engineering_milestone(
                [boundary], boundary, ASOF
            )["status"],
            "Planned",
        )

    def test_blocked_engineering_member(self):
        boundary = activity()
        blocked = activity(
            "WBS-004.03", status="Blocked"
        )

        self.assertEqual(
            engineering_milestone(
                [boundary, blocked], boundary, ASOF
            )["status"],
            "Blocked",
        )

    def test_schedule_hold(self):
        boundary = activity()
        held = activity(
            "WBS-004.03",
            schedule_note="HOLD: prerequisite outstanding",
        )

        self.assertEqual(
            engineering_milestone(
                [boundary, held], boundary, ASOF
            )["status"],
            "Blocked",
        )

    def test_delayed_member(self):
        boundary = activity()
        delayed = activity(
            "WBS-004.03",
            forecast_end="2027-02-01",
        )

        self.assertEqual(
            engineering_milestone(
                [boundary, delayed], boundary, ASOF
            )["status"],
            "At risk",
        )

    def test_in_progress(self):
        boundary = activity(
            status="In Progress",
            actual_start="2026-12-30",
        )

        self.assertEqual(
            engineering_milestone(
                [boundary], boundary, ASOF
            )["status"],
            "In progress",
        )

    def test_all_members_completed(self):
        boundary = activity(
            status="Complete",
            actual_end="2026-12-31",
        )

        result = engineering_milestone(
            [boundary], boundary, ASOF
        )

        self.assertEqual(result["status"], "Complete")
        self.assertEqual(result["actual_end"], "2026-12-31")

    def test_latest_actual_completion(self):
        boundary = activity(
            status="Complete",
            actual_end="2026-12-30",
        )

        member = activity(
            "WBS-025.01",
            status="Complete",
            actual_end="2026-12-31",
        )

        result = engineering_milestone(
            [boundary, member], boundary, ASOF
        )

        self.assertEqual(result["actual_end"], "2026-12-31")

    def test_forecast_fallback(self):
        boundary = activity(forecast_end="")

        result = engineering_milestone(
            [boundary], boundary, ASOF
        )

        self.assertEqual(
            result["forecast_end"], boundary["baseline_end"]
        )

    def test_actual_date_priority(self):
        row = activity(
            status="Complete",
            actual_end="2026-12-31",
        )

        self.assertEqual(
            selected_date(row), "2026-12-31"
        )

    def test_forecast_date_priority(self):
        row = activity(forecast_end="2027-02-01")

        self.assertEqual(
            selected_date(row), "2027-02-01"
        )

    def test_baseline_date_fallback(self):
        row = activity(forecast_end="")

        self.assertEqual(
            selected_date(row), row["baseline_end"]
        )

    def test_source_immutability(self):
        boundary = activity()
        rows = [boundary]
        before = deepcopy(rows)

        engineering_milestone(rows, boundary, ASOF)

        self.assertEqual(rows, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
