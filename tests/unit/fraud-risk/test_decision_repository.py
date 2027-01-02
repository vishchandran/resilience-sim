"""Atomic decision and idempotency contract tests."""

import unittest
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import uuid4

from application.domain.clearance import (
    ComplianceEvidence,
    ScreeningIdentity,
)
from application.domain.screening import Decision, RiskFacts
from application.infrastructure.decision_repository import (
    DecisionConflict,
    FraudRequest,
    fingerprint,
    screen_and_record,
)
from application.infrastructure.repository import (
    RiskDataUnavailable,
)


MODULE = "application.infrastructure.decision_repository"


class DecisionRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.request = FraudRequest(
            operation_id=uuid4(),
            identity=ScreeningIdentity(
                transaction_id=uuid4(),
                customer_id=uuid4(),
                correlation_id=uuid4(),
                product="WIRE",
            ),
            compliance_decision_id=uuid4(),
            amount=Decimal('500'),
            currency='CAD',
            normalized_exposure=Decimal('500'),
        )

        self.connection = MagicMock()
        self.cursor = (
            self.connection.cursor.return_value
            .__enter__.return_value
        )

        self.now = datetime.now(timezone.utc)

        self.facts = RiskFacts(
            aml_passed=True,
            profile_updated_at=self.now,
            risk_level="LOW",
            recent_risk_events=0,
            cumulative_exposure=Decimal("1500"),
        )

        self.allocate = self.start_patch(
            "allocate_attempt", return_value=(1, None)
        )

        self.aml_evidence = ComplianceEvidence(
            decision_id=self.request.compliance_decision_id,
            operation_id=uuid4(),
            identity=self.request.identity,
            decision="PASS",
            policy_version="synthetic-aml-v1",
            enhanced_screening=False,
        )

        self.clearance = self.start_patch(
            "verify_clearance",
            return_value=self.aml_evidence,
        )

        self.load = self.start_patch(
            "load_risk_facts",
            return_value=(self.now, self.facts),
        )

        self.persist_attempt = self.start_patch(
            "persist_payment_attempt",
            return_value=True,
        )

        self.include_exposure = self.start_patch(
            "include_current_payment",
            side_effect=lambda cursor, identity, facts,
            now, amount: facts,
        )

        self.elevate = self.start_patch(
            "persist_elevation", return_value=False
        )

        self.cursor.fetchone.side_effect = [
            None, (uuid4(),)
        ]

    def start_patch(self, name, **kwargs):
        patcher = patch(
            f"{MODULE}.{name}", **kwargs
        )

        self.addCleanup(patcher.stop)
        return patcher.start()

    def existing(self, request_hash):
        return (
            uuid4(),
            "PASS",
            "BASELINE",
            "synthetic-fraud-v1",
            {
                "request_fingerprint": request_hash,
                "reason_code": "FRAUD_CLEAR",
                "refresh_required": False,
            },
        )

    def test_aml_enhanced_screening_propagated(self):
        self.clearance.return_value = replace(
            self.aml_evidence,
            enhanced_screening=True,
        )

        self.load.return_value = (
            self.now,
            replace(
                self.facts,
                enhanced_screening=True,
            ),
        )

        _, result = screen_and_record(
            self.connection, self.request
        )

        self.load.assert_called_once_with(
            self.cursor,
            self.request.identity.customer_id,
            aml_passed=True,
            enhanced_screening=True,
        )

        self.assertEqual(
            result.screening_type,
            "ENHANCED",
        )

    def test_new_decision_and_outbox(self):
        _, result = screen_and_record(
            self.connection, self.request
        )

        self.assertTrue(result.may_proceed)

        queries = [
            call.args[0]
            for call in self.cursor.execute.call_args_list
        ]

        self.assertTrue(any(
            "INSERT INTO risk_decisions" in query
            for query in queries
        ))

        self.assertTrue(any(
            "INSERT INTO outbox_events" in query
            for query in queries
        ))

        self.connection.__enter__.assert_called_once()
        self.connection.__exit__.assert_called_once()

    def test_replay_does_not_rescreen(self):
        existing = self.existing(
            fingerprint(self.request)
        )

        self.cursor.fetchone.side_effect = [existing]

        decision_id, result = screen_and_record(
            self.connection, self.request
        )

        self.assertEqual(decision_id, existing[0])
        self.assertTrue(result.may_proceed)

        self.allocate.assert_not_called()
        self.clearance.assert_not_called()
        self.load.assert_not_called()
        self.elevate.assert_not_called()

    def test_conflicting_operation(self):
        self.cursor.fetchone.side_effect = [
            self.existing("different-fingerprint")
        ]

        with self.assertRaises(DecisionConflict):
            screen_and_record(
                self.connection, self.request
            )

    def test_unverified_aml_holds(self):
        self.clearance.return_value = None

        _, result = screen_and_record(
            self.connection, self.request
        )

        self.assertFalse(result.may_proceed)
        self.load.assert_not_called()

    def test_missing_risk_data_holds(self):
        self.load.side_effect = RiskDataUnavailable()

        _, result = screen_and_record(
            self.connection, self.request
        )

        self.assertEqual(
            result.decision, Decision.UNAVAILABLE
        )

    def test_threshold_review_persisted(self):
        self.load.return_value = (
            self.now,
            replace(
                self.facts,
                recent_risk_events=3,
            ),
        )

        _, result = screen_and_record(
            self.connection, self.request
        )

        self.assertEqual(
            result.decision, Decision.REVIEW
        )

        self.elevate.assert_called_once_with(
            self.cursor,
            self.request.identity.customer_id,
            result,
        )

    def test_outbox_failure_propagates(self):
        def execute(query, *args):
            if "INSERT INTO outbox_events" in query:
                raise RuntimeError("Simulated write failure")

        self.cursor.execute.side_effect = execute

        with self.assertRaises(RuntimeError):
            screen_and_record(
                self.connection, self.request
            )

        self.assertIs(
            self.connection.__exit__.call_args.args[0],
            RuntimeError,
        )

    def test_retry_lineage_persisted(self):
        previous = uuid4()
        self.allocate.return_value = (2, previous)

        screen_and_record(
            self.connection, self.request
        )

        self.allocate.assert_called_once_with(
            self.cursor, self.request.identity
        )

        inserts = [
            call.args
            for call in self.cursor.execute.call_args_list
            if "INSERT INTO risk_decisions" in call.args[0]
        ]

        self.assertEqual(len(inserts), 1)
        self.assertEqual(
            inserts[0][1][-2:],
            (2, previous),
        )

    def test_terminal_retry_stops_screening(self):
        from application.domain.retry import RetryNotAllowed

        self.allocate.side_effect = RetryNotAllowed(
            "Terminal decision"
        )

        with self.assertRaises(RetryNotAllowed):
            screen_and_record(
                self.connection, self.request
            )

        self.clearance.assert_not_called()
        self.load.assert_not_called()
        self.elevate.assert_not_called()

        self.assertFalse(any(
            "INSERT INTO" in call.args[0]
            for call in self.cursor.execute.call_args_list
        ))

    def test_retry_limit_stops_screening(self):
        from application.domain.retry import RetryNotAllowed

        self.allocate.side_effect = RetryNotAllowed(
            "Attempt limit reached"
        )

        with self.assertRaises(RetryNotAllowed):
            screen_and_record(
                self.connection, self.request
            )

        self.load.assert_not_called()

    def test_payment_attempt_integrated(self):
        screen_and_record(
            self.connection, self.request
        )

        self.persist_attempt.assert_called_once_with(
            self.cursor,
            self.request.identity,
            self.request.amount,
            self.request.currency,
            self.request.normalized_exposure,
        )

        self.include_exposure.assert_called_once()

    def test_unverified_aml_does_not_record_attempt(self):
        self.clearance.return_value = None

        screen_and_record(
            self.connection, self.request
        )

        self.persist_attempt.assert_not_called()
        self.include_exposure.assert_not_called()

    def test_replay_does_not_record_attempt_again(self):
        self.cursor.fetchone.side_effect = [
            self.existing(fingerprint(self.request))
        ]

        screen_and_record(
            self.connection, self.request
        )

        self.persist_attempt.assert_not_called()
        self.include_exposure.assert_not_called()

    def test_fingerprint_binds_payment_amount(self):
        other = replace(
            self.request,
            amount=Decimal("600"),
            normalized_exposure=Decimal("600"),
        )

        self.assertNotEqual(
            fingerprint(self.request),
            fingerprint(other),
        )

    def test_equivalent_decimal_fingerprint(self):
        other = replace(
            self.request,
            amount=Decimal("500.0000"),
        )

        self.assertEqual(
            fingerprint(self.request),
            fingerprint(other),
        )

    def test_fingerprint_binds_aml_decision(self):
        other = replace(
            self.request,
            compliance_decision_id=uuid4(),
        )

        self.assertNotEqual(
            fingerprint(self.request),
            fingerprint(other),
        )


if __name__ == "__main__":
    unittest.main()
