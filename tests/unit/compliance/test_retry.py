import unittest
from dataclasses import replace
from types import SimpleNamespace

from application.domain.screening import Decision
from application.domain.retry import (
    PreviousAttempt,
    RetryNotAllowed,
    next_attempt,
)


class RetryTests(unittest.TestCase):

    def setUp(self):
        self.request = SimpleNamespace(
            customer_id="customer-1",
            correlation_id="correlation-1",
        )
        self.previous = PreviousAttempt(
            decision_id="decision-1",
            customer_id="customer-1",
            correlation_id="correlation-1",
            decision=Decision.UNAVAILABLE,
            attempt_number=1,
        )

    def test_initial_attempt(self):
        self.assertEqual(
            next_attempt(self.request, None),
            (1, None),
        )

    def test_unavailable_retry(self):
        self.assertEqual(
            next_attempt(self.request, self.previous),
            (2, "decision-1"),
        )

    def test_final_permitted_attempt(self):
        self.assertEqual(
            next_attempt(
                self.request,
                replace(self.previous, attempt_number=2),
            ),
            (3, "decision-1"),
        )

    def test_retry_limit(self):
        with self.assertRaises(RetryNotAllowed):
            next_attempt(
                self.request,
                replace(self.previous, attempt_number=3),
            )

    def test_terminal_decisions(self):
        for decision in (
            Decision.PASS,
            Decision.REVIEW,
            Decision.REJECT,
        ):
            with self.subTest(decision=decision):
                with self.assertRaises(RetryNotAllowed):
                    next_attempt(
                        self.request,
                        replace(self.previous, decision=decision),
                    )

    def test_customer_identity_mismatch(self):
        self.request.customer_id = "different-customer"
        with self.assertRaises(RetryNotAllowed):
            next_attempt(self.request, self.previous)

    def test_correlation_identity_mismatch(self):
        self.request.correlation_id = "different-correlation"
        with self.assertRaises(RetryNotAllowed):
            next_attempt(self.request, self.previous)
