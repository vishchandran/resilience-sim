"""Contingency publication safeguard regression."""

import unittest
from datetime import date
from decimal import Decimal
from copy import deepcopy

from contingency_control import validated_utilization

ASOF = date(2026, 12, 28)


def draw(**changes):
    row = {
        "id": "CONT-001",
        "date": "2026-12-28",
        "amount": "100",
        "approval_ref": "DEC-099",
        "status": "Approved",
    }
    row.update(changes)
    return row


class ContingencyControlTests(unittest.TestCase):

    def test_empty_register(self):
        self.assertEqual(
            validated_utilization([], ASOF), Decimal("0")
        )

    def test_pending_draw(self):
        self.assertEqual(
            validated_utilization(
                [draw(status="Pending")], ASOF
            ), Decimal("0")
        )

    def test_rejected_draw(self):
        self.assertEqual(
            validated_utilization(
                [draw(status="Rejected")], ASOF
            ), Decimal("0")
        )

    def test_unreconciled_approved_draw(self):
        with self.assertRaisesRegex(
            ValueError, "authorized expenditure"
        ):
            validated_utilization([draw()], ASOF)

    def test_future_draw(self):
        with self.assertRaisesRegex(ValueError, "Future-dated"):
            validated_utilization(
                [draw(date="2026-12-29")], ASOF
            )

    def test_missing_approval(self):
        with self.assertRaisesRegex(ValueError, "Missing"):
            validated_utilization(
                [draw(approval_ref="")], ASOF
            )

    def test_negative_draw(self):
        with self.assertRaises(ValueError):
            validated_utilization(
                [draw(amount="-100")], ASOF
            )

    def test_zero_draw(self):
        with self.assertRaises(ValueError):
            validated_utilization(
                [draw(amount="0")], ASOF
            )

    def test_nonfinite_draw(self):
        with self.assertRaises(ValueError):
            validated_utilization(
                [draw(amount="NaN")], ASOF
            )

    def test_duplicate_identity(self):
        with self.assertRaises(ValueError):
            validated_utilization(
                [draw(status="Pending")] * 2, ASOF
            )

    def test_source_immutability(self):
        rows = [draw(status="Pending")]
        before = deepcopy(rows)
        validated_utilization(rows, ASOF)
        self.assertEqual(rows, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
