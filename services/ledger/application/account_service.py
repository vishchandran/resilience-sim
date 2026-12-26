"""Read-only account application orchestration."""

from dataclasses import dataclass
from uuid import UUID

from .domain.accounts import Account, Balance, Posting
from .domain.repository import (
    AccountRepository,
    PostingBoundary,
)


DEFAULT_HISTORY_LIMIT = 25
MAX_HISTORY_LIMIT = 100


class InvalidAccountRequest(ValueError):
    """Invalid account request parameters."""


class AccountNotFound(LookupError):
    """Missing or inaccessible account."""


class RepositoryIntegrityError(RuntimeError):
    """Repository response violated its contract."""


@dataclass(frozen=True)
class PostingPage:
    postings: tuple[Posting, ...]
    next_boundary: PostingBoundary | None


def require_uuid(value, field: str) -> UUID:
    if not isinstance(value, UUID):
        raise InvalidAccountRequest(f"Invalid {field}")
    return value


class AccountService:
    def __init__(self, repository: AccountRepository):
        self._repository = repository

    def list_accounts(
        self,
        customer_id: UUID,
    ) -> tuple[Account, ...]:
        require_uuid(customer_id, "customer identifier")

        return self._repository.list_accounts(customer_id)

    def get_balance(
        self,
        customer_id: UUID,
        account_id: UUID,
    ) -> Balance:
        require_uuid(customer_id, "customer identifier")
        require_uuid(account_id, "account identifier")

        balance = self._repository.get_balance(
            customer_id,
            account_id,
        )

        if balance is None:
            raise AccountNotFound("Account not found")

        if balance.account_id != account_id:
            raise RepositoryIntegrityError(
                "Unexpected account in balance response"
            )

        return balance

    def get_history(
        self,
        customer_id: UUID,
        account_id: UUID,
        limit: int = DEFAULT_HISTORY_LIMIT,
        boundary: PostingBoundary | None = None,
    ) -> PostingPage:
        require_uuid(customer_id, "customer identifier")
        require_uuid(account_id, "account identifier")

        if (
            type(limit) is not int
            or not 1 <= limit <= MAX_HISTORY_LIMIT
        ):
            raise InvalidAccountRequest(
                "History limit must be between 1 and 100"
            )

        if (
            boundary is not None
            and not isinstance(boundary, PostingBoundary)
        ):
            raise InvalidAccountRequest(
                "Invalid history boundary"
            )

        postings = self._repository.get_postings(
            customer_id,
            account_id,
            limit + 1,
            boundary,
        )

        if postings is None:
            raise AccountNotFound("Account not found")

        if len(postings) > limit + 1:
            raise RepositoryIntegrityError(
                "Repository exceeded requested limit"
            )

        previous = (
            boundary.ordering_key()
            if boundary is not None
            else None
        )

        for posting in postings:
            key = PostingBoundary.from_posting(
                posting
            ).ordering_key()

            if previous is not None and key >= previous:
                raise RepositoryIntegrityError(
                    "Invalid posting order or boundary"
                )

            previous = key

        visible = tuple(postings[:limit])

        next_boundary = (
            PostingBoundary.from_posting(visible[-1])
            if len(postings) > limit
            else None
        )

        return PostingPage(
            postings=visible,
            next_boundary=next_boundary,
        )
