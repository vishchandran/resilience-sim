"""Customer-scoped account repository contracts."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from .accounts import (
    Account,
    Balance,
    DomainValidationError,
    Posting,
    validate_timestamp,
)


@dataclass(frozen=True)
class PostingBoundary:
    posted_at: datetime
    journal_id: UUID
    line_number: int

    def __post_init__(self):
        validate_timestamp(self.posted_at)

        if not isinstance(self.journal_id, UUID):
            raise DomainValidationError(
                "Invalid boundary journal identifier"
            )

        if (
            type(self.line_number) is not int
            or not 1 <= self.line_number <= 2147483647
        ):
            raise DomainValidationError(
                "Invalid boundary line number"
            )

    @classmethod
    def from_posting(cls, posting: Posting):
        return cls(
            posted_at=posting.posted_at,
            journal_id=posting.journal_id,
            line_number=posting.line_number,
        )

    def ordering_key(self):
        return (
            self.posted_at,
            self.journal_id,
            self.line_number,
        )


class AccountRepository(Protocol):
    """All operations require an explicit customer scope."""

    def list_accounts(
        self,
        customer_id: UUID,
    ) -> tuple[Account, ...]:
        ...

    def get_balance(
        self,
        customer_id: UUID,
        account_id: UUID,
    ) -> Balance | None:
        ...

    def get_postings(
        self,
        customer_id: UUID,
        account_id: UUID,
        limit: int,
        boundary: PostingBoundary | None,
    ) -> tuple[Posting, ...] | None:
        """
        Return None for missing or non-owned accounts.

        Return an empty tuple for an owned account
        with no matching postings.

        Results must be ordered by timestamp,
        journal UUID and line number, descending.

        Ownership and posting retrieval must use
        a consistent database snapshot.
        """
        ...
