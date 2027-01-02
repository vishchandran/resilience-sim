"""Atomic fraud decisions and durable audit events."""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID, uuid4

from application.domain.clearance import ScreeningIdentity
from application.domain.screening import (
    Decision,
    FraudResult,
    evaluate,
)
from application.infrastructure.clearance_repository import (
    verify_clearance,
)
from application.infrastructure.profile_repository import (
    persist_elevation,
)
from application.infrastructure.repository import (
    RiskDataUnavailable,
    load_risk_facts,
    lock_customer,
)


from application.infrastructure.retry_repository import (
    allocate_attempt,
)


from application.domain.events import validate_amount
from application.domain.profile_provider import ProfileUnavailable
from application.infrastructure.profile_refresh_repository import persist_observation
from application.domain.normalization import (
    NORMALIZATION_VERSION,
    normalize_exposure,
)
from application.infrastructure.payment_attempt import (
    persist_payment_attempt,
)
from application.infrastructure.current_exposure import (
    include_current_payment,
)


class DecisionConflict(Exception):
    """An operation identity was reused with different content."""


@dataclass(frozen=True)
class FraudRequest:
    operation_id: UUID
    identity: ScreeningIdentity
    compliance_decision_id: UUID
    amount: Decimal
    currency: str
    normalized_exposure: Decimal

    def __post_init__(self):
        if not isinstance(self.operation_id, UUID):
            raise ValueError("Invalid operation identity")

        if not isinstance(self.identity, ScreeningIdentity):
            raise ValueError("Invalid screening identity")

        if not isinstance(self.compliance_decision_id, UUID):
            raise ValueError("Invalid Compliance decision")

        validate_amount(self.amount)
        validate_amount(self.normalized_exposure)

        if (
            not isinstance(self.currency, str)
            or len(self.currency) != 3
            or not self.currency.isascii()
            or not self.currency.isalpha()
            or not self.currency.isupper()
        ):
            raise ValueError("Invalid currency")

        expected = normalize_exposure(
            self.amount, self.currency
        )

        if self.normalized_exposure != expected:
            raise ValueError(
                "Payment normalization mismatch"
            )


def fingerprint(request):
    identity = request.identity

    payload = {
        "operation_id": str(request.operation_id),
        "transaction_id": str(identity.transaction_id),
        "customer_id": str(identity.customer_id),
        "correlation_id": str(identity.correlation_id),
        "product": identity.product,
        "normalization_version": NORMALIZATION_VERSION,
        "amount": format(request.amount, ".4f"),
        "currency": request.currency,
        "normalized_exposure": format(
            request.normalized_exposure, ".4f"
        ),
        "compliance_decision_id": str(
            request.compliance_decision_id
        ),
    }

    return hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def replay(row, request_hash):
    decision_id, decision, screening_type, policy, evidence = row

    if evidence.get("request_fingerprint") != request_hash:
        raise DecisionConflict("Fraud operation conflict")

    return decision_id, FraudResult(
        decision=Decision(decision),
        reason_code=evidence["reason_code"],
        screening_type=screening_type,
        policy_version=policy,
        refresh_required=evidence["refresh_required"],
    )


def screen_and_record(
    connection, request, *, observation=None
):
    """Evaluate and persist within one customer-serialized transaction."""

    identity = request.identity
    request_hash = fingerprint(request)

    with connection:
        with connection.cursor() as cursor:

            lock_customer(cursor, identity.customer_id)

            cursor.execute(
                """
                SELECT decision_id, decision,
                       screening_type, policy_version,
                       evidence
                FROM risk_decisions
                WHERE operation_id = %s
                """,
                (request.operation_id,),
            )

            existing = cursor.fetchone()

            if existing is not None:
                return replay(existing, request_hash)

            attempt_number, previous_decision_id = (
                allocate_attempt(cursor, identity)
            )

            clearance = verify_clearance(
                cursor,
                identity,
                request.compliance_decision_id,
            )

            cleared = clearance is not None
            enhanced = (
                clearance.enhanced_screening
                if cleared else False
            )

            facts = None
            assessed_at = None

            if not cleared:
                result = FraudResult(
                    decision=Decision.UNAVAILABLE,
                    reason_code="AML_CLEARANCE_NOT_VERIFIED",
                    screening_type="BASELINE",
                )
            else:
                try:
                    persist_payment_attempt(
                        cursor,
                        identity,
                        request.amount,
                        request.currency,
                        request.normalized_exposure,
                    )

                    assessed_at, facts = load_risk_facts(
                        cursor,
                        identity.customer_id,
                        aml_passed=True,
                        enhanced_screening=enhanced,
                    )

                    if (
                        observation is not None
                        and evaluate(
                            facts, assessed_at
                        ).refresh_required
                    ):
                        try:
                            persist_observation(
                                cursor,
                                identity.customer_id,
                                observation,
                            )
                        except ProfileUnavailable:
                            pass

                        assessed_at, facts = load_risk_facts(
                            cursor,
                            identity.customer_id,
                            aml_passed=True,
                            enhanced_screening=enhanced,
                        )

                    facts = include_current_payment(
                        cursor,
                        identity,
                        facts,
                        assessed_at,
                        request.normalized_exposure,
                    )

                    result = evaluate(facts, assessed_at)

                except RiskDataUnavailable:
                    result = FraudResult(
                        decision=Decision.UNAVAILABLE,
                        reason_code="RISK_DATA_UNAVAILABLE",
                        screening_type=(
                            "ENHANCED" if enhanced else "BASELINE"
                        ),
                    )

            decision_id = uuid4()

            evidence = {
                "request_fingerprint": request_hash,
                "correlation_id": str(
                    identity.correlation_id
                ),
                "compliance_decision_id": str(
                    request.compliance_decision_id
                ),
                "aml_clearance_verified": cleared,
                "aml_enhanced_screening": enhanced,
                "normalization_version": NORMALIZATION_VERSION,
                "amount": format(request.amount, ".4f"),
                "currency": request.currency,
                "normalized_exposure": format(
                    request.normalized_exposure, ".4f"
                ),
                "reason_code": result.reason_code,
                "refresh_required": result.refresh_required,
                "synthetic": True,
                "attempt_number": attempt_number,
                "previous_decision_id": (
                    str(previous_decision_id)
                    if previous_decision_id
                    else None
                ),
            }

            if facts is not None:
                evidence["risk_snapshot"] = {
                    "assessed_at": assessed_at.isoformat(),
                    "risk_level": facts.risk_level,
                    "recent_risk_events": (
                        facts.recent_risk_events
                    ),
                    "cumulative_exposure": str(
                        facts.cumulative_exposure
                    ),
                    "profile_updated_at": (
                        facts.profile_updated_at.isoformat()
                        if facts.profile_updated_at
                        else None
                    ),
                    "elevated_until": (
                        facts.elevated_until.isoformat()
                        if facts.elevated_until
                        else None
                    ),
                }

            cursor.execute(
                """
                INSERT INTO risk_decisions (
                    decision_id, operation_id,
                    customer_id, transaction_id,
                    product, screening_type,
                    policy_version, decision, evidence,
                    attempt_number, previous_decision_id
                )
                VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,
                    %s,%s
                )
                ON CONFLICT (operation_id) DO NOTHING
                RETURNING decision_id
                """,
                (
                    decision_id,
                    request.operation_id,
                    identity.customer_id,
                    identity.transaction_id,
                    identity.product,
                    result.screening_type,
                    result.policy_version,
                    result.decision.value,
                    json.dumps(evidence),
                    attempt_number,
                    previous_decision_id,
                ),
            )

            if cursor.fetchone() is None:
                cursor.execute(
                    """
                    SELECT decision_id, decision,
                           screening_type, policy_version,
                           evidence
                    FROM risk_decisions
                    WHERE operation_id = %s
                    """,
                    (request.operation_id,),
                )

                existing = cursor.fetchone()

                if existing is None:
                    raise DecisionConflict(
                        "Decision replay unavailable"
                    )

                return replay(existing, request_hash)

            persist_elevation(
                cursor,
                identity.customer_id,
                result,
            )

            event = {
                "decision_id": str(decision_id),
                "operation_id": str(request.operation_id),
                "transaction_id": str(
                    identity.transaction_id
                ),
                "customer_id": str(identity.customer_id),
                "correlation_id": str(
                    identity.correlation_id
                ),
                "product": identity.product,
                "decision": result.decision.value,
                "attempt_number": attempt_number,
                "previous_decision_id": (
                    str(previous_decision_id)
                    if previous_decision_id
                    else None
                ),
                "reason_code": result.reason_code,
                "policy_version": result.policy_version,
                "compliance_decision_id": str(
                    request.compliance_decision_id
                ),
            }

            cursor.execute(
                """
                INSERT INTO outbox_events (
                    event_id, aggregate_id,
                    event_type, payload
                )
                VALUES (%s,%s,%s,%s::jsonb)
                """,
                (
                    uuid4(),
                    identity.transaction_id,
                    "fraud.screening.completed",
                    json.dumps(event),
                ),
            )

            return decision_id, result
