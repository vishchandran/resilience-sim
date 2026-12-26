
from ..domain.accounts import Posting, PostingDirection
from ..domain.repository import PostingBoundary

"""PostgreSQL read repository for customer accounts."""

from uuid import UUID

from sqlalchemy import text

from ..account_service import (
    InvalidAccountRequest,
    RepositoryIntegrityError,
)
from ..domain.accounts import (
    Account,
    AccountStatus,
    Balance,
)


LIST_ACCOUNTS_SQL = """
SELECT
    a.account_id,
    a.currency,
    a.status
FROM public.accounts AS a
WHERE a.customer_id = :customer_id
  AND a.account_type = 'CUSTOMER'
ORDER BY a.account_id ASC
"""


GET_BALANCE_SQL = """
SELECT
    a.account_id,
    a.currency,
    b.posted_balance,
    b.reserved_balance,
    b.updated_at AS as_of
FROM public.accounts AS a
LEFT JOIN public.account_balances AS b
    ON b.account_id = a.account_id
WHERE a.customer_id = :customer_id
  AND a.account_id = :account_id
  AND a.account_type = 'CUSTOMER'
"""


def _require_uuid(value, field):
    if not isinstance(value, UUID):
        raise InvalidAccountRequest(f"Invalid {field}")



OWNED_ACCOUNT_SQL = """
SELECT a.account_id
FROM public.accounts AS a
WHERE a.customer_id = :customer_id
  AND a.account_id = :account_id
  AND a.account_type = 'CUSTOMER'
"""

POSTING_HISTORY_SQL = """
SELECT
    j.journal_id,
    l.line_number,
    j.transaction_id,
    l.direction,
    l.amount,
    l.currency,
    j.created_at AS posted_at
FROM public.journal_lines AS l
JOIN public.journals AS j
    ON j.journal_id = l.journal_id
JOIN public.accounts AS a
    ON a.account_id = l.account_id
WHERE a.customer_id = :customer_id
  AND a.account_id = :account_id
  AND a.account_type = 'CUSTOMER'
"""

POSTING_BOUNDARY_SQL = """
AND (j.created_at, j.journal_id, l.line_number)
    < (:posted_at, :journal_id, :line_number)
"""

POSTING_ORDER_SQL = """
ORDER BY
    j.created_at DESC,
    j.journal_id DESC,
    l.line_number DESC
LIMIT :limit
"""


class PostgresAccountRepository:
    """Read-only access to customer-owned ledger accounts."""

    def __init__(self, engine):
        self._engine = engine

    def list_accounts(
        self,
        customer_id: UUID,
    ) -> tuple[Account, ...]:
        _require_uuid(customer_id, "customer identifier")

        with self._engine.connect() as connection:
            with connection.begin():
                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                rows = connection.execute(
                    text(LIST_ACCOUNTS_SQL),
                    {"customer_id": customer_id},
                ).mappings().all()

                return tuple(
                    Account(
                        account_id=row["account_id"],
                        currency=row["currency"],
                        status=AccountStatus(row["status"]),
                    )
                    for row in rows
                )

    def get_balance(
        self,
        customer_id: UUID,
        account_id: UUID,
    ) -> Balance | None:
        _require_uuid(customer_id, "customer identifier")
        _require_uuid(account_id, "account identifier")

        with self._engine.connect() as connection:
            with connection.begin():
                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                row = connection.execute(
                    text(GET_BALANCE_SQL),
                    {
                        "customer_id": customer_id,
                        "account_id": account_id,
                    },
                ).mappings().one_or_none()

                if row is None:
                    return None

                if any(
                    row[field] is None
                    for field in (
                        "posted_balance",
                        "reserved_balance",
                        "as_of",
                    )
                ):
                    raise RepositoryIntegrityError(
                        "Owned account has no valid balance record"
                    )

                return Balance(
                    account_id=row["account_id"],
                    currency=row["currency"],
                    posted_balance=row["posted_balance"],
                    reserved_balance=row["reserved_balance"],
                    as_of=row["as_of"],
                )


    def get_postings(
        self,
        customer_id,
        account_id,
        limit,
        boundary=None,
    ):
        _require_uuid(customer_id, "customer_id")
        _require_uuid(account_id, "account_id")

        if type(limit) is not int or not 1 <= limit <= 101:
            raise InvalidAccountRequest(
                "Invalid repository history limit"
            )

        if boundary is not None and not isinstance(
            boundary, PostingBoundary
        ):
            raise InvalidAccountRequest(
                "Invalid posting boundary"
            )

        ownership_parameters = {
            "customer_id": customer_id,
            "account_id": account_id,
        }

        parameters = {
            **ownership_parameters,
            "limit": limit,
        }

        query = POSTING_HISTORY_SQL

        if boundary is not None:
            query += POSTING_BOUNDARY_SQL

            parameters.update({
                "posted_at": boundary.posted_at,
                "journal_id": boundary.journal_id,
                "line_number": boundary.line_number,
            })

        query += POSTING_ORDER_SQL

        with self._engine.connect() as connection:
            with connection.begin():
                connection.execute(
                    text("SET TRANSACTION READ ONLY")
                )

                owned = connection.execute(
                    text(OWNED_ACCOUNT_SQL),
                    ownership_parameters,
                ).scalar_one_or_none()

                if owned is None:
                    return None

                rows = connection.execute(
                    text(query),
                    parameters,
                ).mappings().all()

                return tuple(
                    Posting(
                        journal_id=row["journal_id"],
                        line_number=row["line_number"],
                        transaction_id=row["transaction_id"],
                        direction=PostingDirection(
                            row["direction"]
                        ),
                        amount=row["amount"],
                        currency=row["currency"],
                        posted_at=row["posted_at"],
                    )
                    for row in rows
                )
