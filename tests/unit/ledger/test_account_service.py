from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from application.account_service import (
    AccountNotFound,
    AccountService,
    InvalidAccountRequest,
    RepositoryIntegrityError,
)

from application.domain.accounts import (
    Account,
    AccountStatus,
    Balance,
    Posting,
    PostingDirection,
)

from application.domain.repository import PostingBoundary


CUSTOMER_A = UUID(int=1)
CUSTOMER_B = UUID(int=2)
CUSTOMER_EMPTY = UUID(int=3)
ACCOUNT_A = UUID(int=11)
ACCOUNT_B = UUID(int=12)
MISSING = UUID(int=99)
JOURNAL = UUID(int=100)

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


def make_posting(number):
    return Posting(
        journal_id=JOURNAL,
        line_number=number,
        transaction_id=None,
        direction=PostingDirection.DEBIT,
        amount=Decimal("10.0000"),
        currency="CAD",
        posted_at=NOW,
    )


class TestRepository:
    __test__ = False

    def __init__(self):
        self.owners = {
            ACCOUNT_A: CUSTOMER_A,
            ACCOUNT_B: CUSTOMER_B,
        }

        self.postings = {
            ACCOUNT_A: tuple(
                make_posting(n)
                for n in range(120, 0, -1)
            ),
            ACCOUNT_B: (),
        }

        self.calls = []

    def list_accounts(self, customer_id):
        self.calls.append(("list", customer_id))

        return tuple(
            Account(
                account_id,
                "CAD",
                AccountStatus.ACTIVE,
            )
            for account_id, owner in self.owners.items()
            if owner == customer_id
        )

    def get_balance(self, customer_id, account_id):
        self.calls.append(
            ("balance", customer_id, account_id)
        )

        if self.owners.get(account_id) != customer_id:
            return None

        return Balance(
            account_id,
            "CAD",
            Decimal("1000.0000"),
            Decimal("100.0000"),
            NOW,
        )

    def get_postings(
        self,
        customer_id,
        account_id,
        limit,
        boundary,
    ):
        self.calls.append(
            (
                "history",
                customer_id,
                account_id,
                limit,
                boundary,
            )
        )

        if self.owners.get(account_id) != customer_id:
            return None

        postings = self.postings[account_id]

        if boundary is not None:
            postings = tuple(
                posting
                for posting in postings
                if PostingBoundary.from_posting(
                    posting
                ).ordering_key() < boundary.ordering_key()
            )

        return postings[:limit]


@pytest.fixture
def repository():
    return TestRepository()


@pytest.fixture
def service(repository):
    return AccountService(repository)


def test_customer_scoped_account_listing(service):
    assert [
        a.account_id
        for a in service.list_accounts(CUSTOMER_A)
    ] == [ACCOUNT_A]

    assert [
        a.account_id
        for a in service.list_accounts(CUSTOMER_B)
    ] == [ACCOUNT_B]


def test_empty_account_listing(service):
    assert service.list_accounts(CUSTOMER_EMPTY) == ()


def test_balance(service):
    balance = service.get_balance(CUSTOMER_A, ACCOUNT_A)

    assert balance.available_balance == Decimal("900.0000")


@pytest.mark.parametrize(
    "account_id",
    [ACCOUNT_B, MISSING],
)
def test_missing_and_nonowned_balance(service, account_id):
    with pytest.raises(
        AccountNotFound,
        match="^Account not found$",
    ):
        service.get_balance(CUSTOMER_A, account_id)


@pytest.mark.parametrize(
    "account_id",
    [ACCOUNT_B, MISSING],
)
def test_missing_and_nonowned_history(service, account_id):
    with pytest.raises(
        AccountNotFound,
        match="^Account not found$",
    ):
        service.get_history(CUSTOMER_A, account_id)


def test_owned_empty_history(service):
    page = service.get_history(CUSTOMER_B, ACCOUNT_B)

    assert page.postings == ()
    assert page.next_boundary is None


def test_default_page_size(service, repository):
    page = service.get_history(CUSTOMER_A, ACCOUNT_A)

    assert len(page.postings) == 25
    assert repository.calls[-1][3] == 26
    assert page.next_boundary.line_number == 96


@pytest.mark.parametrize("limit", [1, 25, 100])
def test_valid_page_sizes(service, limit):
    page = service.get_history(
        CUSTOMER_A,
        ACCOUNT_A,
        limit,
    )

    assert len(page.postings) == limit
    assert page.next_boundary is not None


@pytest.mark.parametrize(
    "limit",
    [0, -1, 101, 1000, True, 1.5, "25", None],
)
def test_invalid_page_sizes(service, repository, limit):
    with pytest.raises(InvalidAccountRequest):
        service.get_history(
            CUSTOMER_A,
            ACCOUNT_A,
            limit,
        )

    assert repository.calls == []


def test_complete_pagination(service):
    boundary = None
    identifiers = []

    while True:
        page = service.get_history(
            CUSTOMER_A,
            ACCOUNT_A,
            limit=25,
            boundary=boundary,
        )

        identifiers.extend(
            p.posting_id for p in page.postings
        )

        boundary = page.next_boundary

        if boundary is None:
            break

    assert len(identifiers) == 120
    assert len(set(identifiers)) == 120

    assert identifiers == [
        make_posting(n).posting_id
        for n in range(120, 0, -1)
    ]


def test_exact_final_page(service, repository):
    repository.postings[ACCOUNT_A] = tuple(
        make_posting(n)
        for n in range(25, 0, -1)
    )

    page = service.get_history(CUSTOMER_A, ACCOUNT_A)

    assert len(page.postings) == 25
    assert page.next_boundary is None


@pytest.mark.parametrize(
    "customer_id",
    [None, "invalid", 1, True],
)
def test_invalid_customer_identity(
    service,
    repository,
    customer_id,
):
    with pytest.raises(InvalidAccountRequest):
        service.list_accounts(customer_id)

    with pytest.raises(InvalidAccountRequest):
        service.get_balance(customer_id, ACCOUNT_A)

    with pytest.raises(InvalidAccountRequest):
        service.get_history(customer_id, ACCOUNT_A)

    assert repository.calls == []


@pytest.mark.parametrize(
    "account_id",
    [None, "invalid", 1, True],
)
def test_invalid_account_identity(
    service,
    repository,
    account_id,
):
    with pytest.raises(InvalidAccountRequest):
        service.get_balance(CUSTOMER_A, account_id)

    with pytest.raises(InvalidAccountRequest):
        service.get_history(CUSTOMER_A, account_id)

    assert repository.calls == []


def test_invalid_boundary(service, repository):
    with pytest.raises(InvalidAccountRequest):
        service.get_history(
            CUSTOMER_A,
            ACCOUNT_A,
            boundary="invalid",
        )

    assert repository.calls == []


def test_repository_scope_propagation(service, repository):
    service.list_accounts(CUSTOMER_A)
    service.get_balance(CUSTOMER_A, ACCOUNT_A)
    service.get_history(CUSTOMER_A, ACCOUNT_A)

    assert repository.calls[0] == ("list", CUSTOMER_A)

    assert repository.calls[1] == (
        "balance", CUSTOMER_A, ACCOUNT_A
    )

    assert repository.calls[2] == (
        "history", CUSTOMER_A, ACCOUNT_A, 26, None
    )


def test_wrong_balance_account_rejected(
    service,
    repository,
    monkeypatch,
):
    wrong = repository.get_balance(CUSTOMER_B, ACCOUNT_B)

    monkeypatch.setattr(
        repository,
        "get_balance",
        lambda *args: wrong,
    )

    with pytest.raises(RepositoryIntegrityError):
        service.get_balance(CUSTOMER_A, ACCOUNT_A)


@pytest.mark.parametrize(
    "postings",
    [
        (make_posting(1), make_posting(2)),
        (make_posting(1), make_posting(1)),
    ],
)
def test_invalid_repository_order_rejected(
    service,
    repository,
    postings,
):
    repository.postings[ACCOUNT_A] = postings

    with pytest.raises(RepositoryIntegrityError):
        service.get_history(CUSTOMER_A, ACCOUNT_A)


def test_repository_limit_violation(
    service,
    repository,
    monkeypatch,
):
    monkeypatch.setattr(
        repository,
        "get_postings",
        lambda *args: repository.postings[ACCOUNT_A],
    )

    with pytest.raises(RepositoryIntegrityError):
        service.get_history(
            CUSTOMER_A,
            ACCOUNT_A,
            limit=1,
        )


def test_repository_boundary_violation(
    service,
    repository,
    monkeypatch,
):
    posting = make_posting(10)

    monkeypatch.setattr(
        repository,
        "get_postings",
        lambda *args: (posting,),
    )

    with pytest.raises(RepositoryIntegrityError):
        service.get_history(
            CUSTOMER_A,
            ACCOUNT_A,
            boundary=PostingBoundary.from_posting(posting),
        )
