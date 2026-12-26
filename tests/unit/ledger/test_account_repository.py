from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from application.account_service import (
    InvalidAccountRequest,
    RepositoryIntegrityError,
)
from application.domain.accounts import AccountStatus
from application.infrastructure.account_repository import (
    GET_BALANCE_SQL,
    LIST_ACCOUNTS_SQL,
    PostgresAccountRepository,
)


CUSTOMER = UUID(int=1)
ACCOUNT = UUID(int=11)
NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


@pytest.fixture
def database():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    return engine, connection


@pytest.fixture
def repository(database):
    return PostgresAccountRepository(database[0])


def account_row(status="ACTIVE"):
    return {
        "account_id": ACCOUNT,
        "currency": "CAD",
        "status": status,
    }


def balance_row():
    return {
        "account_id": ACCOUNT,
        "currency": "CAD",
        "posted_balance": Decimal("1000.1234"),
        "reserved_balance": Decimal("100.0001"),
        "as_of": NOW,
    }


def query_result(connection):
    return connection.execute.return_value.mappings.return_value


def test_account_listing(repository, database):
    connection = database[1]
    query_result(connection).all.return_value = [account_row()]

    accounts = repository.list_accounts(CUSTOMER)

    assert len(accounts) == 1
    assert accounts[0].account_id == ACCOUNT
    assert accounts[0].currency == "CAD"
    assert accounts[0].status == AccountStatus.ACTIVE


@pytest.mark.parametrize("status", ["ACTIVE", "BLOCKED", "CLOSED"])
def test_account_status_mapping(repository, database, status):
    query_result(database[1]).all.return_value = [
        account_row(status)
    ]

    accounts = repository.list_accounts(CUSTOMER)

    assert accounts[0].status.value == status


def test_empty_account_listing(repository, database):
    query_result(database[1]).all.return_value = []

    assert repository.list_accounts(CUSTOMER) == ()


def test_balance_precision(repository, database):
    query_result(database[1]).one_or_none.return_value = (
        balance_row()
    )

    balance = repository.get_balance(CUSTOMER, ACCOUNT)

    assert balance.posted_balance == Decimal("1000.1234")
    assert balance.reserved_balance == Decimal("100.0001")
    assert balance.available_balance == Decimal("900.1233")
    assert balance.as_of == NOW


def test_missing_or_nonowned_account(repository, database):
    query_result(database[1]).one_or_none.return_value = None

    assert repository.get_balance(CUSTOMER, ACCOUNT) is None


@pytest.mark.parametrize(
    "field",
    ["posted_balance", "reserved_balance", "as_of"],
)
def test_missing_balance_integrity_failure(
    repository,
    database,
    field,
):
    row = balance_row()
    row[field] = None

    query_result(database[1]).one_or_none.return_value = row

    with pytest.raises(RepositoryIntegrityError):
        repository.get_balance(CUSTOMER, ACCOUNT)


def test_list_customer_scope(repository, database):
    connection = database[1]
    query_result(connection).all.return_value = []

    repository.list_accounts(CUSTOMER)

    statement, parameters = connection.execute.call_args.args

    assert "a.customer_id = :customer_id" in str(statement)
    assert "a.account_type = 'CUSTOMER'" in str(statement)
    assert parameters == {"customer_id": CUSTOMER}


def test_balance_customer_and_account_scope(repository, database):
    connection = database[1]
    query_result(connection).one_or_none.return_value = None

    repository.get_balance(CUSTOMER, ACCOUNT)

    statement, parameters = connection.execute.call_args.args

    assert "a.customer_id = :customer_id" in str(statement)
    assert "a.account_id = :account_id" in str(statement)
    assert "a.account_type = 'CUSTOMER'" in str(statement)

    assert parameters == {
        "customer_id": CUSTOMER,
        "account_id": ACCOUNT,
    }


@pytest.mark.parametrize("operation", ["list", "balance"])
def test_explicit_read_only_transaction(
    repository,
    database,
    operation,
):
    connection = database[1]

    query_result(connection).all.return_value = []
    query_result(connection).one_or_none.return_value = None

    if operation == "list":
        repository.list_accounts(CUSTOMER)
    else:
        repository.get_balance(CUSTOMER, ACCOUNT)

    connection.begin.assert_called_once()

    first = connection.execute.call_args_list[0].args[0]

    assert str(first) == "SET TRANSACTION READ ONLY"


@pytest.mark.parametrize("value", [None, "invalid", 1, True])
def test_invalid_customer_rejected(repository, database, value):
    with pytest.raises(InvalidAccountRequest):
        repository.list_accounts(value)

    with pytest.raises(InvalidAccountRequest):
        repository.get_balance(value, ACCOUNT)

    database[0].connect.assert_not_called()


@pytest.mark.parametrize("value", [None, "invalid", 1, True])
def test_invalid_account_rejected(repository, database, value):
    with pytest.raises(InvalidAccountRequest):
        repository.get_balance(CUSTOMER, value)

    database[0].connect.assert_not_called()


def test_parameterized_read_queries():
    for statement in (LIST_ACCOUNTS_SQL, GET_BALANCE_SQL):
        assert statement.strip().startswith("SELECT")
        assert ":customer_id" in statement
        assert str(CUSTOMER) not in statement


def test_database_failure_propagated(repository, database):
    connection = database[1]
    connection.execute.side_effect = RuntimeError(
        "synthetic database failure"
    )

    with pytest.raises(RuntimeError):
        repository.list_accounts(CUSTOMER)

    connection.begin.return_value.__exit__.assert_called_once()
    database[0].connect.return_value.__exit__.assert_called_once()
