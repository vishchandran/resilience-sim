"""Immutable Compliance evidence in the fraud-owned database."""

from application.domain.clearance import (
    ComplianceEvidence,
    ScreeningIdentity,
    has_clearance,
)
from application.infrastructure.repository import lock_customer


class EvidenceConflict(Exception):
    """A Compliance decision identity was reused inconsistently."""


def evidence_values(evidence):
    identity = evidence.identity

    return (
        evidence.decision_id,
        evidence.operation_id,
        identity.transaction_id,
        identity.customer_id,
        identity.correlation_id,
        identity.product,
        evidence.decision,
        evidence.policy_version,
        evidence.enhanced_screening,
    )


def record_compliance_evidence(connection, evidence):
    """Called only by an authenticated Compliance ingestion adapter."""

    values = evidence_values(evidence)

    with connection:
        with connection.cursor() as cursor:
            lock_customer(
                cursor,
                evidence.identity.customer_id,
            )

            cursor.execute(
                """
                INSERT INTO compliance_evidence (
                    decision_id, operation_id,
                    transaction_id, customer_id,
                    correlation_id, product,
                    decision, policy_version, enhanced_screening
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING
                RETURNING decision_id
                """,
                values,
            )

            if cursor.fetchone() is not None:
                return True

            cursor.execute(
                """
                SELECT decision_id, operation_id,
                       transaction_id, customer_id,
                       correlation_id, product,
                       decision, policy_version, enhanced_screening
                FROM compliance_evidence
                WHERE decision_id = %s
                   OR operation_id = %s
                """,
                (
                    evidence.decision_id,
                    evidence.operation_id,
                ),
            )

            existing = cursor.fetchall()

            if (
                len(existing) != 1
                or tuple(existing[0]) != values
            ):
                raise EvidenceConflict(
                    "Compliance evidence conflict"
                )

            return False


def verify_clearance(cursor, identity, decision_id):
    """Verify persisted evidence inside the screening transaction."""

    lock_customer(cursor, identity.customer_id)

    cursor.execute(
        """
        SELECT decision_id, operation_id,
               transaction_id, customer_id,
               correlation_id, product,
               decision, policy_version, enhanced_screening
        FROM compliance_evidence
        WHERE decision_id = %s
        """,
        (decision_id,),
    )

    row = cursor.fetchone()

    if row is None:
        return None

    evidence = ComplianceEvidence(
        decision_id=row[0],
        operation_id=row[1],
        identity=ScreeningIdentity(
            transaction_id=row[2],
            customer_id=row[3],
            correlation_id=row[4],
            product=row[5],
        ),
        decision=row[6],
        policy_version=row[7],
        enhanced_screening=row[8],
    )

    if not has_clearance(identity, evidence):
        return None

    # Contradictory terminal evidence must fail closed.
    # UNAVAILABLE is excluded because approved retries
    # may subsequently obtain a successful decision.
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM compliance_evidence
            WHERE transaction_id = %s
              AND product = %s
              AND decision IN ('REJECT', 'REVIEW')
        )
        """,
        (
            identity.transaction_id,
            identity.product,
        ),
    )

    if cursor.fetchone()[0]:
        return None

    return evidence
