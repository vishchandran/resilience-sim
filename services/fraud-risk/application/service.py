"""Shared fraud screening service orchestration."""

import asyncio

from application.domain.profile_provider import ProfileUnavailable
from application.domain.profile_retrieval import retrieve_observation
from application.domain.screening import evaluate
from application.infrastructure.clearance_repository import (
    verify_clearance,
)
from application.infrastructure.decision_repository import (
    screen_and_record,
)
from application.infrastructure.repository import (
    RiskDataUnavailable,
    load_risk_facts,
)


def requires_refresh(connect, request):
    """Inspect existing evidence without retaining database locks."""

    with connect() as connection:
        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT 1
                FROM risk_decisions
                WHERE operation_id = %s
                """,
                (request.operation_id,),
            )

            if cursor.fetchone() is not None:
                return False

            clearance = verify_clearance(
                cursor,
                request.identity,
                request.compliance_decision_id,
            )

            if clearance is None:
                return False

            try:
                now, facts = load_risk_facts(
                    cursor,
                    request.identity.customer_id,
                    aml_passed=True,
                    enhanced_screening=(
                        clearance.enhanced_screening
                    ),
                )
            except RiskDataUnavailable:
                return False

            return evaluate(
                facts, now
            ).refresh_required


def finalize(connect, request, observation):
    """Revalidate and record the final transactional decision."""

    with connect() as connection:
        return screen_and_record(
            connection,
            request,
            observation=observation,
        )


async def screen_payment(connect, provider, request):
    """Retrieve stale profile evidence before final screening."""

    observation = None

    refresh_required = await asyncio.to_thread(
        requires_refresh,
        connect,
        request,
    )

    if refresh_required:
        try:
            observation = await retrieve_observation(
                provider,
                request.identity.customer_id,
            )
        except ProfileUnavailable:
            observation = None

    return await asyncio.to_thread(
        finalize,
        connect,
        request,
        observation,
    )
