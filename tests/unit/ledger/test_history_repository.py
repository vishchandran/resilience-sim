from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from application.account_service import InvalidAccountRequest
from application.domain.accounts import PostingDirection
from application.domain.repository import PostingBoundary
from application.infrastructure.account_repository import (
    PostgresAccountRepository,
)

CUSTOMER = UUID(int=1)
ACCOUNT = UUID(int=2)
JOURNAL = UUID(int=3)
TRANSACTION = UUID(int=4)
POSTED_AT = datetime(2026, 12, 25, tzinfo=timezone.utc)


@pytest.fixture
def database():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value

    read_only = MagicMock()
    ownership = MagicMock()
    history = MagicMock()

    ownership.scalar_one_or_none.return_value = ACCOUNT

    history.mappings.return_value.all.return_value = [
        {
            "journal_id": JOURNAL,
            "line_number": 1,
            "transaction_id": TRANSACTION,
            "direction": "CREDIT",
            "amount": Decimal("1250.7500"),
            "currency": "CAD",
            "posted_at": POSTED_AT,
        }
    ]

    connection.execute.side_effect = [
        read_only,
        ownership,
        history,
    ]

    return (
        PostgresAccountRepository(engine),
        connection,
        ownership,
        history,
    )


def test_owned_posting_history(database):
    repository, _, _, _ = database

    result = repository.get_postings(
        CUSTOMER, ACCOUNT, 25
    )

    assert len(result) == 1
    assert result[0].journal_id == JOURNAL
    assert result[0].transaction_id == TRANSACTION
    assert result[0].direction == PostingDirection.CREDIT
    assert result[0].amount == Decimal("1250.7500")
    assert result[0].currency == "CAD"
    assert result[0].posted_at == POSTED_AT
    assert result[0].posting_id == f"{JOURNAL}:1"


def test_missing_or_unauthorized_account(database):
    repository, connection, ownership, _ = database

    ownership.scalar_one_or_none.return_value = None

    assert repository.get_postings(
        CUSTOMER, ACCOUNT, 25
    ) is None

    assert connection.execute.call_count == 2


def test_owned_account_with_empty_history(database):
    repository, _, _, history = database

    history.mappings.return_value.all.return_value = []

    assert repository.get_postings(
        CUSTOMER, ACCOUNT, 25
    ) == ()


def test_customer_scope_applied_to_both_queries(database):
    repository, connection, _, _ = database

    repository.get_postings(CUSTOMER, ACCOUNT, 25)

    for call in connection.execute.call_args_list[1:]:
        sql = str(call.args[0])
        parameters = call.args[1]

        assert "a.customer_id = :customer_id" in sql
        assert "a.account_id = :account_id" in sql
        assert "a.account_type = 'CUSTOMER'" in sql

        assert parameters["customer_id"] == CUSTOMER
        assert parameters["account_id"] == ACCOUNT


def test_deterministic_ordering(database):
    repository, connection, _, _ = database

    repository.get_postings(CUSTOMER, ACCOUNT, 26)

    call = connection.execute.call_args_list[2]
    sql = str(call.args[0])

    assert "j.created_at DESC" in sql
    assert "j.journal_id DESC" in sql
    assert "l.line_number DESC" in sql
    assert "LIMIT :limit" in sql
    assert call.args[1]["limit"] == 26


def test_keyset_boundary(database):
    repository, connection, _, _ = database

    boundary = PostingBoundary(
        posted_at=POSTED_AT,
        journal_id=JOURNAL,
        line_number=1,
    )

    repository.get_postings(
        CUSTOMER, ACCOUNT, 26, boundary
    )

    call = connection.execute.call_args_list[2]
    sql = str(call.args[0])
    parameters = call.args[1]

    assert (
        "(j.created_at, j.journal_id, l.line_number)"
        in sql
    )

    assert "< (:posted_at, :journal_id, :line_number)" in sql
    assert parameters["posted_at"] == POSTED_AT
    assert parameters["journal_id"] == JOURNAL
    assert parameters["line_number"] == 1


def test_read_only_transaction(database):
    repository, connection, _, _ = database

    repository.get_postings(CUSTOMER, ACCOUNT, 25)

    assert str(
        connection.execute.call_args_list[0].args[0]
    ) == "SET TRANSACTION READ ONLY"

    connection.begin.assert_called_once()


@pytest.mark.parametrize(
    "limit",
    [0, -1, 102, True, "25", 1.5, None],
)
def test_invalid_limits(database, limit):
    repository, connection, _, _ = database

    with pytest.raises(InvalidAccountRequest):
        repository.get_postings(
            CUSTOMER, ACCOUNT, limit
        )

    connection.execute.assert_not_called()


@pytest.mark.parametrize("limit", [1, 25, 100, 101])
def test_valid_repository_limits(database, limit):
    repository, connection, _, _ = database

    repository.get_postings(CUSTOMER, ACCOUNT, limit)

    assert connection.execute.call_args_list[2].args[1][
        "limit"
    ] == limit


@pytest.mark.parametrize(
    "boundary",
    ["cursor", {}, 1, True],
)
def test_invalid_boundary(database, boundary):
    repository, connection, _, _ = database

    with pytest.raises(InvalidAccountRequest):
        repository.get_postings(
            CUSTOMER, ACCOUNT, 25, boundary
        )

    connection.execute.assert_not_called()


@pytest.mark.parametrize("customer", [None, "invalid", 1])
def test_invalid_customer_identity(database, customer):
    repository, connection, _, _ = database

    with pytest.raises(InvalidAccountRequest):
        repository.get_postings(
            customer, ACCOUNT, 25
        )

    connection.execute.assert_not_called()


@pytest.mark.parametrize("account", [None, "invalid", 1])
def test_invalid_account_identity(database, account):
    repository, connection, _, _ = database

    with pytest.raises(InvalidAccountRequest):
        repository.get_postings(
            CUSTOMER, account, 25
        )

    connection.execute.assert_not_called()
