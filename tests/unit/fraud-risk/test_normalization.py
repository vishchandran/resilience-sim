"""Synthetic monetary normalization tests."""

import unittest
from decimal import Decimal

from application.domain.normalization import (
    NormalizationUnavailable,
    normalize_exposure,
)


class NormalizationTests(unittest.TestCase):

    def test_cad_identity(self):
        self.assertEqual(
            normalize_exposure(
                Decimal("1000"), "CAD"
            ),
            Decimal("1000.0000"),
        )

    def test_usd_normalization(self):
        self.assertEqual(
            normalize_exposure(
                Decimal("800"), "USD"
            ),
            Decimal("1080.0000"),
        )

    def test_eur_normalization(self):
        self.assertEqual(
            normalize_exposure(
                Decimal("100"), "EUR"
            ),
            Decimal("145.0000"),
        )

    def test_gbp_normalization(self):
        self.assertEqual(
            normalize_exposure(
                Decimal("100"), "GBP"
            ),
            Decimal("170.0000"),
        )

    def test_cross_currency_exposure(self):
        exposure = (
            normalize_exposure(
                Decimal("1000"), "CAD"
            )
            + normalize_exposure(
                Decimal("800"), "USD"
            )
        )

        self.assertEqual(
            exposure,
            Decimal("2080.0000"),
        )

    def test_unsupported_currency(self):
        with self.assertRaises(
            NormalizationUnavailable
        ):
            normalize_exposure(
                Decimal("100"), "JPY"
            )

    def test_float_rejected(self):
        with self.assertRaises(ValueError):
            normalize_exposure(100.0, "CAD")

    def test_negative_amount_rejected(self):
        with self.assertRaises(ValueError):
            normalize_exposure(
                Decimal("-100"), "CAD"
            )

    def test_precision_preserved(self):
        self.assertEqual(
            normalize_exposure(
                Decimal("0.0001"), "GBP"
            ),
            Decimal("0.0002"),
        )

    def test_overflow_rejected(self):
        with self.assertRaises(ValueError):
            normalize_exposure(
                Decimal("9999999999999999"),
                "GBP",
            )


if __name__ == "__main__":
    unittest.main()
