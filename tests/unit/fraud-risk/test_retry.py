"""Transaction-level retry policy tests."""

import unittest
from dataclasses import replace
from unittest.mock import Mock
from uuid import uuid4

from application.domain.clearance import ScreeningIdentity
from application.domain.retry import (
    PreviousAttempt,
    RetryNotAllowed,
    next_attempt,
)
from application.infrastructure.retry_repository import (
    allocate_attempt,
)


class RetryTests(unittest.TestCase):

    def setUp(self):
        self.identity = ScreeningIdentity(
            transaction_id=uuid4(),
            customer_id=uuid4(),
            correlation_id=uuid4(),
            product="GMT",
        )

        self.previous = PreviousAttempt(
            decision_id=uuid4(),
            identity=self.identity,
            decision="UNAVAILABLE",
            attempt_number=1,
        )

    def test_first_attempt(self):
        self.assertEqual(
            next_attempt(self.identity, None),
            (1, None),
        )

    def test_second_attempt(self):
        self.assertEqual(
            next_attempt(self.identity, self.previous),
            (2, self.previous.decision_id),
        )

    def test_third_attempt(self):
        previous = replace(
            self.previous, attempt_number=2
        )

        self.assertEqual(
            next_attempt(self.identity, previous),
            (3, previous.decision_id),
        )

    def test_fourth_attempt_blocked(self):
        previous = replace(
            self.previous, attempt_number=3
        )

        with self.assertRaises(RetryNotAllowed):
            next_attempt(self.identity, previous)

    def test_terminal_decisions_blocked(self):
        for decision in ("PASS", "REJECT", "REVIEW"):
            with self.subTest(decision=decision):
                previous = replace(
                    self.previous, decision=decision
                )

                with self.assertRaises(RetryNotAllowed):
                    next_attempt(self.identity, previous)

    def test_changed_customer_blocked(self):
        other = replace(
            self.identity, customer_id=uuid4()
        )

        with self.assertRaises(RetryNotAllowed):
            next_attempt(other, self.previous)

    def test_changed_correlation_blocked(self):
        other = replace(
            self.identity, correlation_id=uuid4()
        )

        with self.assertRaises(RetryNotAllowed):
            next_attempt(other, self.previous)

    def test_database_first_attempt(self):
        cursor = Mock()
        cursor.fetchone.return_value = None

        self.assertEqual(
            allocate_attempt(cursor, self.identity),
            (1, None),
        )

        self.assertIn(
            "pg_advisory_xact_lock",
            cursor.execute.call_args_list[0].args[0],
        )

    def test_database_retry(self):
        cursor = Mock()

        cursor.fetchone.return_value = (
            self.previous.decision_id,
            self.identity.customer_id,
            "UNAVAILABLE",
            1,
            {
                "correlation_id": str(
                    self.identity.correlation_id
                )
            },
        )

        self.assertEqual(
            allocate_attempt(cursor, self.identity),
            (2, self.previous.decision_id),
        )


if __name__ == "__main__":
    unittest.main()
