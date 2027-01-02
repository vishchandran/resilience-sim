"""Persist trusted profile observations without losing risk state."""

from application.domain.profile_provider import (
    ProfileObservation,
    ProfileUnavailable,
)
from application.domain.screening import PROFILE_MAX_AGE
from application.infrastructure.repository import lock_customer


def persist_observation(cursor, customer_id, observation):
    """Persist a newer observation within the caller transaction."""

    if (
        not isinstance(observation, ProfileObservation)
        or observation.customer_id != customer_id
    ):
        raise ProfileUnavailable(
            "Profile observation identity mismatch"
        )

    lock_customer(cursor, customer_id)

    cursor.execute("SELECT clock_timestamp()")
    now = cursor.fetchone()[0]

    age = now - observation.observed_at

    if (
        observation.observed_at > now
        or age > PROFILE_MAX_AGE
    ):
        raise ProfileUnavailable(
            "Profile observation is not current"
        )

    cursor.execute(
        """
        INSERT INTO risk_profiles (
            customer_id,
            risk_level,
            profile_version,
            updated_at,
            source_version
        )
        VALUES (%s, %s, 1, %s, %s)
        ON CONFLICT (customer_id)
        DO UPDATE SET
            risk_level = EXCLUDED.risk_level,
            updated_at = EXCLUDED.updated_at,
            source_version = EXCLUDED.source_version,
            profile_version =
                risk_profiles.profile_version + 1
        WHERE
            EXCLUDED.updated_at > risk_profiles.updated_at
            AND (
                risk_profiles.source_version IS NULL
                OR EXCLUDED.source_version >
                    risk_profiles.source_version
            )
        RETURNING customer_id
        """,
        (
            customer_id,
            observation.risk_level,
            observation.observed_at,
            observation.source_version,
        ),
    )

    if cursor.fetchone() is None:
        raise ProfileUnavailable(
            "Profile observation is not newer"
        )

    return True
