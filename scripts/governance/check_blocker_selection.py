"""Executive management blocker selection regression."""

import unittest
from copy import deepcopy
from datetime import date

from management_attention import select_blockers

ASOF = date(2026, 12, 28)


def activity(
    key,
    status="Blocked",
    due="2027-01-08",
    kind="Activity",
    note="",
):
    return {
        "id": key,
        "activity": key,
        "status": status,
        "activity_type": kind,
        "parent_id": "",
        "baseline_start": due,
        "baseline_end": due,
        "forecast_start": due,
        "forecast_end": due,
        "schedule_note": note,
    }


def dependency(
    pred,
    succ,
    identifier="DEP-0001",
    due="2027-01-08",
    status="Derived",
):
    return {
        "id": identifier,
        "predecessor": pred,
        "successor": succ,
        "type": "Technical",
        "status": status,
        "forecast_date": due,
        "required_date": due,
    }


def issue(target, status="Blocked"):
    return {
        "ID": "ISS-099",
        "Target": target,
        "Status": status,
        "Issue": "Explicit blocking constraint",
        "Priority": "High",
    }


def decision(
    key,
    outcome,
    status="Approved",
    approval="2026-12-27",
):
    return {
        "id": key,
        "status": status,
        "approval_date": approval,
        "description": "Management checkpoint DEP-0001",
        "outcome": outcome,
    }


def run(rows, deps=(), issues=(), decisions=()):
    return select_blockers(
        {
            "wbs": list(rows),
            "dependencies": list(deps),
            "decisions": list(decisions),
        },
        list(issues),
        ASOF,
    )


class BlockerSelectionTests(unittest.TestCase):

    def test_no_blockers(self):
        self.assertEqual(run([]), [])

    def test_one_blocker(self):
        self.assertEqual(
            len(run([activity("WBS-090.01")])), 1
        )

    def test_two_blockers(self):
        self.assertEqual(len(run([
            activity("WBS-090.01"),
            activity("WBS-091.01"),
        ])), 2)

    def test_maximum_three(self):
        rows = [
            activity(f"WBS-090.0{i}")
            for i in range(1, 5)
        ]

        self.assertEqual(len(run(rows)), 3)

    def test_window_inclusive(self):
        self.assertEqual(len(run([
            activity("WBS-090.01", due="2027-01-11")
        ])), 1)

    def test_outside_window(self):
        self.assertEqual(run([
            activity("WBS-090.01", due="2027-01-12")
        ]), [])

    def test_overdue_unresolved(self):
        self.assertEqual(len(run([
            activity("WBS-090.01", due="2026-12-20")
        ])), 1)

    def test_completed_activity(self):
        self.assertEqual(run([
            activity("WBS-090.01", status="Complete")
        ]), [])

    def test_cancelled_activity(self):
        self.assertEqual(run([
            activity("WBS-090.01", status="Cancelled")
        ]), [])

    def test_lowercase_hold(self):
        self.assertEqual(len(run([
            activity(
                "WBS-090.01",
                status="Planned",
                note="hold: acceptance outstanding",
            )
        ])), 1)

    def test_ordinary_dependency_not_blocker(self):
        rows = [
            activity("WBS-090.01", "Planned"),
            activity("WBS-091.01", "Planned"),
        ]

        self.assertEqual(run(rows, [
            dependency("WBS-090.01", "WBS-091.01")
        ]), [])

    def test_connected_blockers_consolidated(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01"),
        ]

        self.assertEqual(len(run(rows, [
            dependency("WBS-090.01", "WBS-091.01")
        ])), 1)

    def test_independent_causes_retained(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01"),
            activity("WBS-092.01", "Planned"),
        ]

        deps = [
            dependency("WBS-090.01", "WBS-092.01"),
            dependency(
                "WBS-091.01", "WBS-092.01",
                "DEP-0002"
            ),
        ]

        self.assertEqual(len(run(rows, deps)), 2)

    def test_resolved_dependency_excluded(self):
        rows = [
            activity("WBS-090.01", due="2027-02-01"),
            activity("WBS-091.01", "Planned"),
        ]

        self.assertEqual(run(rows, [
            dependency(
                "WBS-090.01", "WBS-091.01",
                status="Resolved",
            )
        ]), [])

    def test_issue_level_blocker(self):
        rows = [activity("WBS-090.01", "Planned")]

        result = run(
            rows, issues=[issue("WBS-090.01")]
        )

        self.assertEqual(len(result), 1)
        self.assertIn("ISS-099", result[0]["refs"])

    def test_open_issue_not_automatically_blocker(self):
        self.assertEqual(run(
            [activity("WBS-090.01", "Planned")],
            issues=[issue("WBS-090.01", "Open")],
        ), [])

    def test_closed_issue_excluded(self):
        self.assertEqual(run(
            [activity("WBS-090.01", "Planned")],
            issues=[issue("WBS-090.01", "Closed")],
        ), [])

    def test_completed_issue_target_excluded(self):
        self.assertEqual(run(
            [activity("WBS-090.01", "Complete")],
            issues=[issue("WBS-090.01")],
        ), [])

    def test_direct_gate_priority(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01"),
            activity("WBS-092.01"),
            activity("LIFE-G4", kind="Gate"),
        ]

        self.assertEqual(
            run(rows)[0]["group"], "LIFE-G4"
        )

    def test_dependency_date_determinism(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01", "Planned"),
        ]

        deps = [
            dependency(
                "WBS-090.01", "WBS-091.01",
                due="2027-01-08",
            ),
            dependency(
                "WBS-090.01", "WBS-091.01",
                "DEP-0002", "2027-01-05",
            ),
        ]

        self.assertEqual(
            run(rows, deps),
            run(rows, list(reversed(deps))),
        )

        self.assertIn("Jan 5", run(rows, deps)[0]["impact"])

    def test_superseded_checkpoint(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01", "Planned"),
        ]

        deps = [
            dependency("WBS-090.01", "WBS-091.01")
        ]

        decisions = [
            decision("DEC-090", "January 4: Old checkpoint."),
            decision(
                "DEC-091",
                "Supersedes DEC-090. January 5: New checkpoint.",
            ),
        ]

        result = run(rows, deps, decisions=decisions)[0]

        self.assertNotIn("Old checkpoint", result["action"])
        self.assertIn("New checkpoint", result["action"])

    def test_future_checkpoint_authority(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01", "Planned"),
        ]

        deps = [
            dependency("WBS-090.01", "WBS-091.01")
        ]

        decisions = [
            decision(
                "DEC-090",
                "January 4: Unauthorized checkpoint.",
                approval="2026-12-29",
            )
        ]

        result = run(rows, deps, decisions=decisions)[0]

        self.assertNotIn(
            "Unauthorized checkpoint", result["action"]
        )

    def test_row_order_determinism(self):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01"),
            activity("WBS-092.01"),
        ]

        self.assertEqual(
            run(rows), run(list(reversed(rows)))
        )

    def test_source_immutability(self):
        rows = [activity("WBS-090.01")]
        before = deepcopy(rows)

        run(rows)

        self.assertEqual(rows, before)



class FinalBlockerAssuranceTests(unittest.TestCase):

    def gate_run(self, status, approval="", kind="Authorization"):
        row = activity(
            "R1-G3", "Planned", kind="Gate"
        )

        return select_blockers(
            {
                "wbs": [row],
                "dependencies": [],
                "decisions": [],
                "stage-gates": [{
                    "id": "R1-G3-AUTH",
                    "gate": "R1-G3",
                    "record_type": kind,
                    "status": status,
                    "approval_date": approval,
                    "due_date": "2027-01-08",
                    "criterion": "Mandatory production authorization",
                }],
            },
            [],
            ASOF,
        )

    def test_formal_gate_hold(self):
        result = self.gate_run("HOLD")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["status"], "HOLD")
        self.assertIn("R1-G3-AUTH", result[0]["refs"])

    def test_pending_gate_not_blocker(self):
        self.assertEqual(self.gate_run("Pending"), [])

    def test_approved_gate_not_blocker(self):
        self.assertEqual(self.gate_run("Approved"), [])

    def test_future_gate_authority_excluded(self):
        self.assertEqual(
            self.gate_run("HOLD", "2026-12-29"), []
        )

    def test_non_authorization_record_excluded(self):
        self.assertEqual(
            self.gate_run("HOLD", kind="Criterion"), []
        )

    def chain(self, middle_status="Planned", edge_status="Derived"):
        rows = [
            activity("WBS-090.01"),
            activity("WBS-091.01", middle_status),
            activity("R1-G3", "Planned", kind="Gate"),
            activity("WBS-001.01"),
        ]

        deps = [
            dependency("WBS-090.01", "WBS-091.01"),
            dependency(
                "WBS-091.01", "R1-G3",
                "DEP-0002", status=edge_status
            ),
        ]

        return rows, deps

    def test_transitive_gate_priority(self):
        rows, deps = self.chain()
        self.assertEqual(
            run(rows, deps)[0]["group"], "WBS-090.01"
        )

    def test_completed_intermediate_stops_propagation(self):
        rows, deps = self.chain("Complete")
        self.assertEqual(
            run(rows, deps)[0]["group"], "WBS-001.01"
        )

    def test_resolved_edge_stops_propagation(self):
        rows, deps = self.chain(edge_status="Resolved")
        self.assertEqual(
            run(rows, deps)[0]["group"], "WBS-001.01"
        )

    def test_cycle_terminates(self):
        rows, deps = self.chain()
        deps.append(dependency(
            "R1-G3", "WBS-091.01", "DEP-0003"
        ))
        self.assertEqual(len(run(rows, deps)), 2)

    def test_transitive_order_and_source_integrity(self):
        rows, deps = self.chain()
        before = deepcopy((rows, deps))

        result = run(rows, deps)

        self.assertEqual(
            result,
            run(list(reversed(rows)), list(reversed(deps)))
        )
        self.assertEqual((rows, deps), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
