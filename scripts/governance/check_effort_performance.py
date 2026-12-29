"""Independent effort calculation regression."""

import unittest
from decimal import Decimal
from copy import deepcopy

from effort_performance import effort_values, hours, variance_label


def fixture(
    baseline=685.5,
    actual=81.566667,
    remaining=596.5,
    forecast=None,
):
    if forecast is None:
        forecast = actual + remaining

    return {
        "data": {
            "wbs": [
                {
                    "id": "WBS-001.01",
                    "parent_id": "",
                    "baseline_hours": str(baseline),
                }
            ]
        },
        "actual_effort": actual,
        "program_remaining_effort": remaining,
        "program_forecast_effort": forecast,
    }


class EffortPerformanceTests(unittest.TestCase):

    def test_exact_checkpoint_values(self):
        self.assertEqual(
            effort_values(fixture()),
            tuple(map(Decimal, (
                "685.5", "678.066667",
                "81.566667", "596.5"
            )))
        )

    def test_exact_favorable_values(self):
        self.assertEqual(
            effort_values(fixture(100, 20, 70)),
            tuple(map(Decimal, ("100", "90", "20", "70")))
        )

    def test_exact_adverse_values(self):
        self.assertEqual(
            effort_values(fixture(100, 20, 95)),
            tuple(map(Decimal, ("100", "115", "20", "95")))
        )

    def test_exact_completed_values(self):
        self.assertEqual(
            effort_values(fixture(100, 95, 0)),
            tuple(map(Decimal, ("100", "95", "95", "0")))
        )

    def test_approved_display_rounding(self):
        self.assertEqual(hours("81.566667"), "81.5h")
        self.assertEqual(hours("678.066667"), "678.0h")
        self.assertEqual(hours("10.25"), "10.5h")
        self.assertEqual(hours("10.24"), "10.0h")

    def test_saving_label(self):
        self.assertEqual(
            variance_label("685.5", "678.066667"),
            (
                "+7.5h forecast saving against approved baseline",
                "#15803D"
            )
        )

    def test_overrun_label(self):
        self.assertEqual(
            variance_label("100", "115"),
            (
                "+15.0h forecast overrun against approved baseline",
                "#B91C1C"
            )
        )

    def test_neutral_label(self):
        self.assertEqual(
            variance_label("100", "100"),
            (
                "Forecast aligned with approved baseline",
                "#64748B"
            )
        )

    def test_parent_rollup_exclusion(self):
        ctx = fixture(100, 20, 70)
        ctx["data"]["wbs"][0]["parent_id"] = "WBS-001"
        ctx["data"]["wbs"].append({
            "id": "WBS-001",
            "parent_id": "",
            "baseline_hours": "100",
        })
        self.assertEqual(
            effort_values(ctx)[0], Decimal("100")
        )

    def test_zero_baseline(self):
        with self.assertRaises(ValueError):
            effort_values(fixture(baseline=0))

    def test_current_checkpoint(self):
        effort_values(fixture())

    def test_favorable_forecast(self):
        effort_values(fixture(
            baseline=100,
            actual=20,
            remaining=70,
        ))

    def test_adverse_forecast(self):
        effort_values(fixture(
            baseline=100,
            actual=20,
            remaining=95,
        ))

    def test_neutral_forecast(self):
        effort_values(fixture(
            baseline=100,
            actual=20,
            remaining=80,
        ))

    def test_completed_program(self):
        effort_values(fixture(
            baseline=100,
            actual=95,
            remaining=0,
        ))

    def test_not_started(self):
        effort_values(fixture(
            baseline=100,
            actual=0,
            remaining=100,
        ))

    def test_fractional_effort(self):
        effort_values(fixture(
            baseline=100.125,
            actual=20.125,
            remaining=79.375,
        ))

    def test_negative_actual(self):
        with self.assertRaises(ValueError):
            effort_values(fixture(actual=-1))

    def test_negative_remaining(self):
        with self.assertRaises(ValueError):
            effort_values(fixture(remaining=-1))

    def test_negative_baseline(self):
        with self.assertRaises(ValueError):
            effort_values(fixture(baseline=-1))

    def test_inconsistent_forecast(self):
        with self.assertRaises(ValueError):
            effort_values(fixture(forecast=700))

    def test_source_immutability(self):
        ctx = fixture()
        before = deepcopy(ctx)

        effort_values(ctx)

        self.assertEqual(ctx, before)

    def test_repeatability(self):
        ctx = fixture()

        self.assertEqual(
            effort_values(ctx),
            effort_values(ctx),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
