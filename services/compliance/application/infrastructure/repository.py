from application.domain.retry import PreviousAttempt, next_attempt

"""Compliance-owned transactional persistence."""

import hashlib
import json
from uuid import uuid4

from application.domain.screening import (
    Decision,
    POLICY_VERSION,
    ScreeningResult,
    evaluate,
)


class IdempotencyConflict(Exception):
    """An operation identifier was reused with different input."""


class PolicyUnavailable(Exception):
    """The required approved synthetic policy is unavailable."""


def request_fingerprint(request):
    payload = {
        key: str(value)
        for key, value in vars(request).items()
    }
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def facts_fingerprint(facts):
    encoded = json.dumps(
        vars(facts), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def screen_and_record(connection, request, facts):
    fingerprint = request_fingerprint(request)
    evidence_fingerprint = facts_fingerprint(facts)

    # Caller supplies a dedicated compliance connection.
    # Decision and outbox insertion share one transaction.
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_xact_lock("
                "hashtextextended(%s, 0))",
                (f"compliance:{request.product}:{request.transaction_id}",),
            )

            cursor.execute(
                """
                SELECT decision_id, decision, reason_code, evidence
                FROM screening_decisions
                WHERE operation_id = %s
                """,
                (str(request.operation_id),),
            )
            existing = cursor.fetchone()

            if existing:
                return _replay(existing, fingerprint, evidence_fingerprint)

            cursor.execute(
                """
                SELECT policy_id
                FROM screening_policies
                WHERE policy_version = %s
                  AND effective_at <= now()
                """,
                (POLICY_VERSION,),
            )
            policy = cursor.fetchone()

            if not policy:
                raise PolicyUnavailable(POLICY_VERSION)

            cursor.execute(
                """
                SELECT decision_id, customer_id,
                       evidence->>'correlation_id',
                       decision, attempt_number
                FROM public.screening_decisions
                WHERE product = %s AND transaction_id = %s
                ORDER BY attempt_number DESC
                LIMIT 1
                """,
                (request.product, request.transaction_id),
            )

            prior = cursor.fetchone()
            previous = None

            if prior is not None:
                previous = PreviousAttempt(
                    decision_id=str(prior[0]),
                    customer_id=str(prior[1]),
                    correlation_id=str(prior[2]),
                    decision=Decision(prior[3]),
                    attempt_number=prior[4],
                )

            attempt_number, previous_decision_id = next_attempt(
                request, previous
            )

            result = evaluate(facts)
            decision_id = str(uuid4())

            evidence = {
                "request_fingerprint": fingerprint,
                "facts_fingerprint": evidence_fingerprint,
                "correlation_id": str(request.correlation_id),
                "policy_version": result.policy_version,
                "enhanced_screening": result.enhanced_screening,
                "screening_facts": vars(facts),
                "synthetic": True,
            }

            cursor.execute(
                """
                INSERT INTO screening_decisions (
                    decision_id, operation_id, transaction_id,
                    customer_id, product, policy_id,
                    decision, reason_code, evidence, attempt_number, previous_decision_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                ON CONFLICT (operation_id) DO NOTHING
                RETURNING decision_id
                """,
                (
                    decision_id,
                    str(request.operation_id),
                    str(request.transaction_id),
                    str(request.customer_id),
                    request.product,
                    str(policy[0]),
                    result.decision.value,
                    result.reason_code,
                    json.dumps(evidence), attempt_number, previous_decision_id
                ),
            )

            if cursor.fetchone() is None:
                cursor.execute(
                    """
                    SELECT decision_id, decision, reason_code, evidence
                    FROM screening_decisions
                    WHERE operation_id = %s
                    """,
                    (str(request.operation_id),),
                )
                existing = cursor.fetchone()
                if existing is None:
                    raise RuntimeError("Decision replay unavailable")
                return _replay(existing, fingerprint, evidence_fingerprint)

            payload = {
                "enhanced_screening": result.enhanced_screening,
                "decision_id": decision_id,
                "operation_id": str(request.operation_id),
                "transaction_id": str(request.transaction_id),
                "customer_id": str(request.customer_id),
                "correlation_id": str(request.correlation_id),
                "product": request.product,
                "decision": result.decision.value,
                "reason_code": result.reason_code,
                "policy_version": result.policy_version,
            }

            cursor.execute(
                """
                INSERT INTO outbox_events (
                    event_id, aggregate_id, event_type, payload
                )
                VALUES (%s, %s, %s, %s::jsonb)
                """,
                (
                    str(uuid4()),
                    decision_id,
                    "compliance.screening.completed",
                    json.dumps(payload),
                ),
            )

            return decision_id, result


def _replay(existing, fingerprint, evidence_fingerprint=None):
    decision_id, decision, reason, evidence = existing

    if isinstance(evidence, str):
        evidence = json.loads(evidence)

    if evidence.get("request_fingerprint") != fingerprint:
        raise IdempotencyConflict(
            "Operation identifier reused with different input"
        )

    if evidence_fingerprint is not None:
        if evidence.get("facts_fingerprint") != evidence_fingerprint:
            raise IdempotencyConflict(
                "Screening evidence differs from original attempt"
            )

    return str(decision_id), ScreeningResult(
        Decision(decision),
        reason,
        evidence["enhanced_screening"],
        evidence["policy_version"],
    )
