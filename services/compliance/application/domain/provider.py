"""Deterministic synthetic screening facts.

Unknown identities fail closed. Facts are never accepted
from an operational API request.
"""

from application.domain.screening import ScreeningFacts


class SyntheticScreeningProvider:

    def __init__(self, fixtures):
        self._fixtures = dict(fixtures)

    def screen(self, request):
        key = (str(request.customer_id), request.product)

        return self._fixtures.get(
            key,
            ScreeningFacts(sanctions_hit=False, high_risk_country=False, elevated_customer_risk=False, elevated_product_risk=False, enhanced_review_required=False, available=False),
        )
