import unittest
from types import SimpleNamespace

from application.domain.provider import SyntheticScreeningProvider
from application.domain.screening import (
    Decision,
    ScreeningFacts,
    evaluate,
)


class ProviderTests(unittest.TestCase):

    def setUp(self):
        self.request = SimpleNamespace(
            customer_id="synthetic-customer",
            product="GMT",
        )

        self.provider = SyntheticScreeningProvider({
            ("synthetic-customer", "GMT"):
                ScreeningFacts(sanctions_hit=False, high_risk_country=False, elevated_customer_risk=False, elevated_product_risk=False, enhanced_review_required=False, available=True),
            ("synthetic-customer", "WIRE"):
                ScreeningFacts(sanctions_hit=True, high_risk_country=False, elevated_customer_risk=False, elevated_product_risk=False, enhanced_review_required=False, available=True),
        })

    def test_known_customer(self):
        result = evaluate(
            self.provider.screen(self.request)
        )
        self.assertEqual(result.decision, Decision.PASS)

    def test_product_specific_screening(self):
        self.request.product = "WIRE"
        result = evaluate(
            self.provider.screen(self.request)
        )
        self.assertEqual(result.decision, Decision.REJECT)

    def test_unknown_customer_fails_closed(self):
        self.request.customer_id = "unknown"
        result = evaluate(
            self.provider.screen(self.request)
        )
        self.assertEqual(
            result.decision,
            Decision.UNAVAILABLE,
        )
        self.assertFalse(result.may_proceed_to_fraud)
