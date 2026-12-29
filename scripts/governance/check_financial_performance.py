"""Regression tests for executive financial calculations."""

import unittest
from decimal import Decimal
from copy import deepcopy

from financial_performance import (
    financial_values,
    variance_label,
    render_financial,
)


def context(
    funding="1200",
    baseline="1000",
    forecast="1000",
    actual="400",
    reserve="200",
    utilized="0",
):
    return {
        "program": {
            "approved_v2_financial_baseline": {
                "approved_funding_envelope": funding
            }
        },
        "base_cost": baseline,
        "forecast": forecast,
        "spent": actual,
        "reserve": reserve,
        "drawn": utilized,
    }


def labels(ctx):
    parts, height = render_financial(
        ctx,
        lambda x, y, label, *args: str(label),
        lambda *args: "",
    )

    assert height > 0

    return [p for p in parts if p]


def shortfalls(ctx):
    return [
        label for label in labels(ctx)
        if label.startswith("Funding shortfall:")
    ]


class FinancialPerformanceTests(unittest.TestCase):

    def test_balanced_funding(self):
        self.assertEqual(
            financial_values(context())["headroom"], 0
        )

    def test_remaining_cost(self):
        self.assertEqual(
            financial_values(context())["remaining"], 600
        )

    def test_favorable_variance(self):
        self.assertEqual(
            variance_label(
                Decimal("1000"), Decimal("900")
            )[0],
            "+$100 forecast saving against approved cost baseline"
        )

    def test_adverse_variance(self):
        self.assertEqual(
            variance_label(
                Decimal("1000"), Decimal("1100")
            )[0],
            "+$100 forecast overrun against approved cost baseline"
        )

    def test_neutral_variance(self):
        self.assertEqual(
            variance_label(
                Decimal("1000"), Decimal("1000")
            )[0],
            "Forecast aligned with approved cost baseline"
        )

    def test_funding_headroom(self):
        self.assertEqual(
            financial_values(
                context(forecast="900")
            )["headroom"], 100
        )

    def test_funding_shortfall(self):
        self.assertEqual(
            shortfalls(context(forecast="1100")),
            ["Funding shortfall: $100"]
        )

    def test_sub_dollar_shortfall(self):
        self.assertEqual(
            shortfalls(context(forecast="1000.25")),
            ["Funding shortfall: less than $1"]
        )

    def test_floating_point_residual(self):
        self.assertEqual(
            shortfalls(
                context(forecast="1000.0000000001")
            ), []
        )

    def test_zero_utilization(self):
        self.assertIn("$0 (0%)", labels(context()))

    def test_partial_utilization(self):
        self.assertIn(
            "$50 (25%)",
            labels(context(forecast="1050", utilized="50"))
        )

    def test_available_reserve(self):
        self.assertEqual(
            financial_values(
                context(forecast="1050", utilized="50")
            )["available_reserve"], 150
        )

    def test_draw_reflected_in_forecast(self):
        self.assertEqual(
            financial_values(
                context(forecast="1050", utilized="50")
            )["headroom"], 0
        )

    def test_full_utilization(self):
        self.assertIn(
            "$200 (100%)",
            labels(context(forecast="1200", utilized="200"))
        )

    def test_fixed_funding(self):
        self.assertEqual(
            financial_values(
                context(forecast="1050", utilized="50")
            )["funding"], 1200
        )

    def test_excessive_draw(self):
        with self.assertRaises(ValueError):
            financial_values(context(utilized="201"))

    def test_negative_draw(self):
        with self.assertRaises(ValueError):
            financial_values(context(utilized="-1"))

    def test_actual_exceeds_forecast(self):
        with self.assertRaises(ValueError):
            financial_values(context(actual="1001"))

    def test_negative_actual(self):
        with self.assertRaises(ValueError):
            financial_values(context(actual="-1"))

    def test_zero_funding(self):
        with self.assertRaises(ValueError):
            financial_values(context(funding="0"))

    def test_zero_baseline(self):
        with self.assertRaises(ValueError):
            financial_values(context(baseline="0"))

    def test_immutable_inputs(self):
        ctx = context()
        before = deepcopy(ctx)

        financial_values(ctx)
        labels(ctx)

        self.assertEqual(ctx, before)

    def test_below_half_cent(self):
        self.assertEqual(
            shortfalls(context(forecast="1000.0049")),
            []
        )

    def test_half_cent_boundary(self):
        self.assertEqual(
            shortfalls(context(forecast="1000.005")),
            ["Funding shortfall: less than $1"]
        )

    def test_one_cent_shortfall(self):
        self.assertEqual(
            shortfalls(context(forecast="1000.01")),
            ["Funding shortfall: less than $1"]
        )

    def test_one_dollar_shortfall(self):
        self.assertEqual(
            shortfalls(context(forecast="1001")),
            ["Funding shortfall: $1"]
        )

    def test_positive_residual(self):
        self.assertEqual(
            shortfalls(
                context(forecast="999.9999999999")
            ), []
        )

    def test_full_precision_preserved(self):
        self.assertEqual(
            financial_values(
                context(forecast="1000.0000000001")
            )["headroom"],
            Decimal("-0.0000000001")
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
