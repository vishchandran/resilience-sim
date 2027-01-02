"""Deterministic synthetic cross-product fraud policy."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

POLICY_VERSION = "synthetic-fraud-v1"
VELOCITY_WINDOW = timedelta(minutes=10)
VELOCITY_THRESHOLD = 3
EXPOSURE_WINDOW = timedelta(hours=24)
EXPOSURE_THRESHOLD = Decimal("2000.0000")
PROFILE_MAX_AGE = timedelta(minutes=15)
REFRESH_DEADLINE_SECONDS = 2
ELEVATED_RISK_DURATION = timedelta(hours=24)


class Decision(str, Enum):
    PASS = "PASS"
    REJECT = "REJECT"
    REVIEW = "REVIEW"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class RiskFacts:
    aml_passed: bool
    profile_updated_at: datetime | None
    risk_level: str
    recent_risk_events: int
    cumulative_exposure: Decimal
    elevated_until: datetime | None = None
    enhanced_screening: bool = False

    def __post_init__(self):
        if type(self.aml_passed) is not bool:
            raise ValueError("Invalid AML status")

        if type(self.enhanced_screening) is not bool:
            raise ValueError("Invalid screening type")

        if self.risk_level not in {
            "LOW", "MEDIUM", "HIGH", "UNKNOWN"
        }:
            raise ValueError("Invalid risk level")

        if (
            type(self.recent_risk_events) is not int
            or self.recent_risk_events < 0
        ):
            raise ValueError("Invalid risk event count")

        if (
            not isinstance(self.cumulative_exposure, Decimal)
            or not self.cumulative_exposure.is_finite()
            or self.cumulative_exposure < 0
        ):
            raise ValueError("Invalid normalized exposure")

        for value in (
            self.profile_updated_at,
            self.elevated_until,
        ):
            if value is not None and (
                not isinstance(value, datetime)
                or value.utcoffset() is None
            ):
                raise ValueError("Timezone-aware timestamp required")


@dataclass(frozen=True)
class FraudResult:
    decision: Decision
    reason_code: str
    screening_type: str
    policy_version: str = POLICY_VERSION
    refresh_required: bool = False

    @property
    def may_proceed(self):
        return self.decision is Decision.PASS


def evaluate(facts: RiskFacts, now: datetime) -> FraudResult:
    """Evaluate trusted risk facts using an explicit UTC-aware clock."""

    if now.utcoffset() is None:
        raise ValueError("Timezone-aware clock required")

    screening_type = (
        "ENHANCED"
        if facts.enhanced_screening
        or facts.risk_level in {"MEDIUM", "HIGH"}
        or (
            facts.elevated_until is not None
            and facts.elevated_until > now
        )
        else "BASELINE"
    )

    def result(decision, reason, refresh=False):
        return FraudResult(
            decision,
            reason,
            screening_type,
            refresh_required=refresh,
        )

    if not facts.aml_passed:
        return result(Decision.REVIEW, "AML_NOT_PASSED")

    if (
        facts.profile_updated_at is None
        or facts.risk_level == "UNKNOWN"
    ):
        return result(
            Decision.UNAVAILABLE,
            "PROFILE_UNAVAILABLE",
            True,
        )

    age = now - facts.profile_updated_at

    if age < timedelta(0) or age > PROFILE_MAX_AGE:
        return result(
            Decision.UNAVAILABLE,
            "PROFILE_NOT_CURRENT",
            True,
        )

    if facts.recent_risk_events >= VELOCITY_THRESHOLD:
        return result(Decision.REVIEW, "VELOCITY_THRESHOLD")

    if facts.cumulative_exposure >= EXPOSURE_THRESHOLD:
        return result(Decision.REVIEW, "EXPOSURE_THRESHOLD")

    if (
        facts.elevated_until is not None
        and facts.elevated_until > now
    ):
        return result(Decision.REVIEW, "ELEVATED_RISK")

    if facts.risk_level == "HIGH":
        return result(Decision.REVIEW, "HIGH_RISK_PROFILE")

    return result(Decision.PASS, "FRAUD_CLEAR")
