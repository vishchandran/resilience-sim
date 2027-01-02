"""Trusted normalization boundary regression tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from application.domain.clearance import ScreeningIdentity
from application.domain.events import RiskEvent
from application.domain.normalization import (
    NormalizationUnavailable,
)
from application.infrastructure.decision_repository import (
    FraudRequest,
    fingerprint,
)
from application.infrastructure.event_repository import (
    EventConflict,
    record_event,
)


class TrustedNormalizationTests(unittest.TestCase):

    def setUp(self):
        self.identity = ScreeningIdentity(
            transaction_id=uuid4(),
            customer_id=uuid4(),
            correlation_id=uuid4(),
            product="WIRE",
        )

        self.request = FraudRequest(
            operation_id=uuid4(),
            identity=self.identity,
            compliance_decision_id=uuid4(),
            amount=Decimal("800"),
            currency="USD",
            normalized_exposure=Decimal("1080"),
        )

        self.event = RiskEvent(
            event_id=uuid4(),
            customer_id=self.identity.customer_id,
            transaction_id=self.identity.transaction_id,
            product="WIRE",
            amount=Decimal("800"),
            currency="USD",
            event_type="PAYMENT_ATTEMPT",
            occurred_at=datetime.now(timezone.utc),
            normalized_exposure=Decimal("1080"),
        )

    def test_valid_normalization_accepted(self):
        self.assertEqual(
            self.request.normalized_exposure,
            Decimal("1080"),
        )

    def test_understated_exposure_rejected(self):
        with self.assertRaises(ValueError):
            replace(
                self.request,
                normalized_exposure=Decimal("800"),
            )

    def test_overstated_exposure_rejected(self):
        with self.assertRaises(ValueError):
            replace(
                self.request,
                normalized_exposure=Decimal("1200"),
            )

    def test_unsupported_currency_rejected(self):
        with self.assertRaises(
            NormalizationUnavailable
        ):
            replace(
                self.request,
                currency="JPY",
            )

    def test_currency_change_bound_to_fingerprint(self):
        other = replace(
            self.request,
            currency="CAD",
            normalized_exposure=Decimal("800"),
        )

        self.assertNotEqual(
            fingerprint(self.request),
            fingerprint(other),
        )

    def test_event_normalization_mismatch(self):
        connection = MagicMock()

        event = replace(
            self.event,
            normalized_exposure=Decimal("800"),
        )

        with self.assertRaises(EventConflict):
            record_event(connection, event)

        connection.cursor.assert_not_called()

    def test_event_unsupported_currency(self):
        connection = MagicMock()

        event = replace(
            self.event,
            currency="JPY",
        )

        with self.assertRaises(
            NormalizationUnavailable
        ):
            record_event(connection, event)

        connection.cursor.assert_not_called()

    def test_valid_event_normalization(self):
        connection = MagicMock()

        cursor = (
            connection.cursor.return_value
            .__enter__.return_value
        )

        cursor.fetchall.return_value = []

        cursor.fetchone.side_effect = [
            (self.event.occurred_at,),
            (self.event.event_id,),
            None,
            (self.event.event_id,),
        ]

        self.assertTrue(
            record_event(connection, self.event)
        )


if __name__ == "__main__":
    unittest.main()
