"""Executive release lifecycle regression tests."""

import unittest
from datetime import date
from copy import deepcopy

from executive_dashboard import (
    current_release,
    RELEASE_EXIT_IDS,
)


ASOF = date(2027, 2, 26)


def fixture():
    return {
        exit_id: {
            "id": exit_id,
            "status": "Planned",
            "actual_end": "",
        }
        for exit_id in RELEASE_EXIT_IDS.values()
    }


def complete(rows, release, day="2027-02-26"):
    rows[RELEASE_EXIT_IDS[release]].update(
        status="Complete",
        actual_end=day,
    )


class ReleaseLifecycleTests(unittest.TestCase):

    def test_initial_release(self):
        self.assertEqual(
            current_release(fixture(), ASOF), "R1"
        )

    def test_g3_does_not_advance_release(self):
        rows = fixture()
        rows["R1-G3"] = {
            "status": "Approved",
            "actual_end": "2027-02-26",
        }
        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_deployment_does_not_advance_release(self):
        rows = fixture()
        rows["WBS-034.01"] = {
            "status": "Complete",
            "actual_end": "2027-02-26",
        }
        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_release_one_exit(self):
        rows = fixture()
        complete(rows, "R1")
        self.assertEqual(
            current_release(rows, ASOF), "R2"
        )

    def test_release_two_exit(self):
        rows = fixture()
        complete(rows, "R1")
        complete(rows, "R2")
        self.assertEqual(
            current_release(rows, ASOF), "R3"
        )

    def test_all_releases_exited(self):
        rows = fixture()

        for release in RELEASE_EXIT_IDS:
            complete(rows, release)

        self.assertIsNone(current_release(rows, ASOF))

    def test_missing_actual_evidence(self):
        rows = fixture()
        complete(rows, "R1", "")

        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_future_dated_exit(self):
        rows = fixture()
        complete(rows, "R1", "2027-02-27")

        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_blocked_release_exit(self):
        rows = fixture()
        rows[RELEASE_EXIT_IDS["R1"]]["status"] = "Blocked"

        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_out_of_sequence_completion(self):
        rows = fixture()
        complete(rows, "R2")

        self.assertEqual(
            current_release(rows, ASOF), "R1"
        )

    def test_missing_release_exit_record(self):
        rows = fixture()
        del rows[RELEASE_EXIT_IDS["R1"]]

        with self.assertRaises(KeyError):
            current_release(rows, ASOF)

    def test_source_immutability(self):
        rows = fixture()
        before = deepcopy(rows)

        current_release(rows, ASOF)

        self.assertEqual(rows, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
