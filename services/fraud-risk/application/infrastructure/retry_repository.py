"""Transaction-serialized screening attempt allocation."""

from uuid import UUID

from application.domain.clearance import ScreeningIdentity
from application.domain.retry import (
    PreviousAttempt,
    next_attempt,
)


def allocate_attempt(cursor, identity):
    cursor.execute(
        """
        SELECT pg_advisory_xact_lock(
            hashtextextended(%s, 0)
        )
        """,
        (
            f"fraud-transaction:"
            f"{identity.product}:"
            f"{identity.transaction_id}",
        ),
    )

    cursor.execute(
        """
        SELECT decision_id, customer_id,
               decision, attempt_number,
               evidence
        FROM risk_decisions
        WHERE product = %s
          AND transaction_id = %s
        ORDER BY attempt_number DESC
        LIMIT 1
        """,
        (
            identity.product,
            identity.transaction_id,
        ),
    )

    row = cursor.fetchone()

    if row is None:
        return next_attempt(identity, None)

    previous = PreviousAttempt(
        decision_id=row[0],
        identity=ScreeningIdentity(
            transaction_id=identity.transaction_id,
            customer_id=row[1],
            correlation_id=UUID(
                row[4]["correlation_id"]
            ),
            product=identity.product,
        ),
        decision=row[2],
        attempt_number=row[3],
    )

    return next_attempt(identity, previous)
