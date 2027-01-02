"""Trusted AML evidence and replay contract tests."""

import unittest
from dataclasses import replace
from unittest.mock import MagicMock
from uuid import uuid4

from application.domain.clearance import (
    ComplianceEvidence,
    ScreeningIdentity,
    has_clearance,
)
from application.infrastructure.clearance_repository import (
    EvidenceConflict,
    evidence_values,
    record_compliance_evidence,
    verify_clearance,
)


class ClearanceTests(unittest.TestCase):

    def setUp(self):
        self.identity = ScreeningIdentity(
            transaction_id=uuid4(),
            customer_id=uuid4(),
            correlation_id=uuid4(),
            product="WIRE",
        )

        self.evidence = ComplianceEvidence(
            decision_id=uuid4(),
            operation_id=uuid4(),
            identity=self.identity,
            decision="PASS",
            policy_version="synthetic-aml-v1",
            enhanced_screening=False,
        )

        self.connection = MagicMock()
        self.cursor = (
            self.connection.cursor.return_value
            .__enter__.return_value
        )

    def test_invalid_enhanced_indicator(self):
        with self.assertRaises(ValueError):
            replace(
                self.evidence,
                enhanced_screening="false",
            )

    def test_enhanced_evidence_preserved(self):
        enhanced = replace(
            self.evidence,
            enhanced_screening=True,
        )

        self.cursor.fetchone.side_effect = [
            evidence_values(enhanced),
            (False,),
        ]

        result = verify_clearance(
            self.cursor,
            self.identity,
            enhanced.decision_id,
        )

        self.assertEqual(result, enhanced)
        self.assertTrue(result.enhanced_screening)

    def test_enhanced_evidence_conflict(self):
        self.cursor.fetchone.return_value = None
        self.cursor.fetchall.return_value = [
            evidence_values(
                replace(
                    self.evidence,
                    enhanced_screening=True,
                )
            )
        ]

        with self.assertRaises(EvidenceConflict):
            record_compliance_evidence(
                self.connection, self.evidence
            )

    def test_matching_pass(self):
        self.assertTrue(
            has_clearance(self.identity, self.evidence)
        )

    def test_missing_evidence(self):
        self.assertFalse(
            has_clearance(self.identity, None)
        )

    def test_caller_boolean_not_evidence(self):
        self.assertFalse(
            has_clearance(self.identity, True)
        )

    def test_other_transaction(self):
        other = replace(
            self.identity, transaction_id=uuid4()
        )
        self.assertFalse(
            has_clearance(other, self.evidence)
        )

    def test_other_customer(self):
        other = replace(
            self.identity, customer_id=uuid4()
        )
        self.assertFalse(
            has_clearance(other, self.evidence)
        )

    def test_other_correlation(self):
        other = replace(
            self.identity, correlation_id=uuid4()
        )
        self.assertFalse(
            has_clearance(other, self.evidence)
        )

    def test_other_product(self):
        other = replace(
            self.identity, product="GMT"
        )
        self.assertFalse(
            has_clearance(other, self.evidence)
        )

    def test_nonpass_decisions(self):
        for decision in (
            "REJECT", "REVIEW", "UNAVAILABLE"
        ):
            with self.subTest(decision=decision):
                self.assertFalse(
                    has_clearance(
                        self.identity,
                        replace(
                            self.evidence,
                            decision=decision,
                        ),
                    )
                )

    def test_new_evidence(self):
        self.cursor.fetchone.return_value = (
            self.evidence.decision_id,
        )

        self.assertTrue(
            record_compliance_evidence(
                self.connection, self.evidence
            )
        )

    def test_identical_replay(self):
        self.cursor.fetchone.return_value = None
        self.cursor.fetchall.return_value = [
            evidence_values(self.evidence)
        ]

        self.assertFalse(
            record_compliance_evidence(
                self.connection, self.evidence
            )
        )

    def test_conflicting_replay(self):
        self.cursor.fetchone.return_value = None
        self.cursor.fetchall.return_value = [
            evidence_values(
                replace(self.evidence, decision="REJECT")
            )
        ]

        with self.assertRaises(EvidenceConflict):
            record_compliance_evidence(
                self.connection, self.evidence
            )

    def test_database_clearance(self):
        self.cursor.fetchone.side_effect = [
            evidence_values(self.evidence),
            (False,),
        ]

        self.assertTrue(
            verify_clearance(
                self.cursor,
                self.identity,
                self.evidence.decision_id,
            )
        )

    def test_database_missing_clearance(self):
        self.cursor.fetchone.return_value = None

        self.assertFalse(
            verify_clearance(
                self.cursor,
                self.identity,
                self.evidence.decision_id,
            )
        )

    def test_contradictory_terminal_evidence(self):
        self.cursor.fetchone.side_effect = [
            evidence_values(self.evidence),
            (True,),
        ]

        self.assertFalse(
            verify_clearance(
                self.cursor,
                self.identity,
                self.evidence.decision_id,
            )
        )


if __name__ == "__main__":
    unittest.main()
