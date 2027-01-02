"""Transaction-level exposure aggregation contract."""

import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

from application.infrastructure.repository import (
    RiskDataUnavailable,
    load_risk_facts,
)


class ExposureTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime(
            2027, 1, 1, 12, 0, tzinfo=timezone.utc
        )
        self.cursor = Mock()

    def load(self, exposure, invalid):
        self.cursor.fetchone.side_effect = [
            (self.now,),
            ("LOW", self.now, None),
            (2,),
            (exposure, invalid),
        ]

        return load_risk_facts(
            self.cursor,
            uuid4(),
            aml_passed=True,
        )

    def test_transaction_grouping(self):
        self.load(Decimal("1000"), 0)

        query = self.cursor.execute.call_args_list[4].args[0]

        self.assertIn(
            "GROUP BY product, transaction_id",
            query,
        )
        self.assertIn(
            "MAX(normalized_exposure)",
            query,
        )

    def test_inconsistent_exposure_detection(self):
        with self.assertRaises(RiskDataUnavailable):
            self.load(Decimal("1000"), 1)

    def test_missing_exposure_detection(self):
        with self.assertRaises(RiskDataUnavailable):
            self.load(Decimal("0"), 1)

    def test_normalized_amount_preserved(self):
        _, facts = self.load(Decimal("1000.1234"), 0)

        self.assertEqual(
            facts.cumulative_exposure,
            Decimal("1000.1234"),
        )


if __name__ == "__main__":
    unittest.main()
