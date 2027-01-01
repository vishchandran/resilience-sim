import unittest
from dataclasses import replace
from itertools import product
from uuid import uuid4

from application.domain.screening import (
    Decision,
    ScreeningFacts,
    ScreeningRequest,
    evaluate,
)
from application.infrastructure.repository import (
    IdempotencyConflict,
    _replay,
    request_fingerprint,
    facts_fingerprint,
)


BASE = ScreeningFacts(
    sanctions_hit=False,
    high_risk_country=False,
    elevated_customer_risk=False,
    elevated_product_risk=False,
    enhanced_review_required=False,
    available=True,
)


class ScreeningTests(unittest.TestCase):
    def test_baseline_pass(self):
        result = evaluate(BASE)
        self.assertEqual(result.decision, Decision.PASS)
        self.assertTrue(result.may_proceed_to_fraud)

    def test_sanctions_reject(self):
        result = evaluate(replace(BASE, sanctions_hit=True))
        self.assertEqual(result.decision, Decision.REJECT)

    def test_country_review(self):
        result = evaluate(replace(BASE, high_risk_country=True))
        self.assertEqual(result.decision, Decision.REVIEW)

    def test_customer_enhanced_pass(self):
        result = evaluate(
            replace(BASE, elevated_customer_risk=True)
        )
        self.assertTrue(result.enhanced_screening)
        self.assertEqual(result.decision, Decision.PASS)

    def test_product_enhanced_review(self):
        result = evaluate(replace(
            BASE,
            elevated_product_risk=True,
            enhanced_review_required=True,
        ))
        self.assertEqual(result.decision, Decision.REVIEW)

    def test_independent_enhanced_review(self):
        result = evaluate(replace(
            BASE,
            enhanced_review_required=True,
        ))
        self.assertEqual(result.decision, Decision.REVIEW)
        self.assertTrue(result.enhanced_screening)
        self.assertFalse(result.may_proceed_to_fraud)

    def test_unavailable_always_holds(self):
        for values in product((False, True), repeat=5):
            facts = ScreeningFacts(*values, available=False)
            self.assertEqual(
                evaluate(facts).decision,
                Decision.UNAVAILABLE,
            )

    def test_exhaustive_fail_closed(self):
        for values in product((False, True), repeat=6):
            facts = ScreeningFacts(*values)
            result = evaluate(facts)
            if not facts.available:
                self.assertFalse(result.may_proceed_to_fraud)
            if facts.sanctions_hit or facts.high_risk_country:
                self.assertFalse(result.may_proceed_to_fraud)

    def test_invalid_facts(self):
        with self.assertRaises(ValueError):
            replace(BASE, available="true")

    def test_invalid_product(self):
        with self.assertRaises(ValueError):
            ScreeningRequest(
                uuid4(), uuid4(), uuid4(), uuid4(), "OTHER"
            )

    def test_fingerprint_stable(self):
        request = ScreeningRequest(
            uuid4(), uuid4(), uuid4(), uuid4(), "GMT"
        )
        self.assertEqual(
            request_fingerprint(request),
            request_fingerprint(request),
        )
        self.assertNotEqual(
            request_fingerprint(request),
            request_fingerprint(replace(request, product="WIRE")),
        )

    def test_facts_fingerprint_stable(self):
        self.assertEqual(
            facts_fingerprint(BASE),
            facts_fingerprint(BASE),
        )

    def test_facts_fingerprint_changes(self):
        for field in vars(BASE):
            changed = replace(
                BASE, **{field: not getattr(BASE, field)}
            )
            self.assertNotEqual(
                facts_fingerprint(BASE),
                facts_fingerprint(changed),
            )

    def test_changed_evidence_rejected(self):
        existing = (
            "decision-1", "PASS", "BASELINE_PASS",
            {
                "request_fingerprint": "original",
                "facts_fingerprint": facts_fingerprint(BASE),
                "enhanced_screening": False,
                "policy_version": "synthetic-aml-v1",
            },
        )
        with self.assertRaises(IdempotencyConflict):
            _replay(
                existing,
                "original",
                facts_fingerprint(
                    replace(BASE, sanctions_hit=True)
                ),
            )

    def test_idempotent_replay(self):
        evidence = {
            "request_fingerprint": "original",
            "enhanced_screening": False,
            "policy_version": "synthetic-aml-v1",
        }
        existing = ("decision-1", "PASS", "BASELINE_PASS", evidence)
        decision_id, result = _replay(existing, "original")
        self.assertEqual(decision_id, "decision-1")
        self.assertEqual(result.decision, Decision.PASS)

    def test_idempotency_conflict(self):
        existing = (
            "decision-1",
            "PASS",
            "BASELINE_PASS",
            {"request_fingerprint": "original"},
        )
        with self.assertRaises(IdempotencyConflict):
            _replay(existing, "different")


if __name__ == "__main__":
    unittest.main()
