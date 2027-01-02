from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.domain.quotation import PaymentDetails
from application.infrastructure.quote_repository import (
    QuoteConflict,
    details_payload,
    request_fingerprint,
)
from application.infrastructure.confirmation_repository import (
    ConfirmationRequest,
    confirm_quote,
    validate_confirmation_lineage,
)


NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def request_data():
    return ConfirmationRequest(
        operation_id=uuid4(),
        quote_id=uuid4(),
        transaction_id=uuid4(),
        details=PaymentDetails(
            customer_id=uuid4(),
            source_account_id=uuid4(),
            product="GMT",
            source_currency="CAD",
            target_currency="USD",
            source_amount=Decimal("100.0000"),
            beneficiary_name="Synthetic Beneficiary",
            beneficiary_account="SYNTHETIC-001",
            beneficiary_country="US",
            payment_purpose="Synthetic payment",
        ),
        confirmed=True,
    )


@pytest.fixture
def previous(request_data):
    quote_id = uuid4()

    return (
        quote_id,
        request_data.details.customer_id,
        details_payload(request_data.details),
        NOW,
        quote_id,
        NOW + timedelta(seconds=1),
    )


def test_first_confirmation(request_data):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    cursor.fetchone.side_effect = [
        (False,),
        None,
    ]

    validate_confirmation_lineage(
        cursor, request_data
    )


def test_valid_reconfirmation(request_data, previous):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    cursor.fetchall.return_value = [
        (previous[0], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        previous,
    ]

    validate_confirmation_lineage(
        cursor, request_data
    )


def test_duplicate_quote_rejected(request_data):
    cursor = MagicMock()
    cursor.fetchall.return_value = []
    cursor.fetchone.return_value = (True,)

    with pytest.raises(QuoteConflict):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_different_customer_rejected(
    request_data, previous
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    row = list(previous)
    row[1] = uuid4()

    cursor.fetchall.return_value = [
        (row[4], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        tuple(row),
    ]

    with pytest.raises(
        QuoteConflict, match="ownership"
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


@pytest.mark.parametrize(
    "predecessor", [None, "unrelated"]
)
def test_invalid_lineage_rejected(
    request_data, previous, predecessor
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    row = list(previous)
    row[4] = (
        None if predecessor is None else uuid4()
    )

    cursor.fetchall.return_value = [
        (row[4], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        tuple(row),
    ]

    with pytest.raises(
        QuoteConflict, match="latest confirmed"
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_premature_replacement_rejected(
    request_data, previous
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    row = list(previous)
    row[5] = NOW - timedelta(microseconds=1)

    cursor.fetchall.return_value = [
        (row[4], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        tuple(row),
    ]

    with pytest.raises(
        QuoteConflict, match="before"
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_exact_predecessor_expiry_allowed(
    request_data, previous
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    row = list(previous)
    row[5] = NOW

    cursor.fetchall.return_value = [
        (row[4], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        tuple(row),
    ]

    validate_confirmation_lineage(
        cursor, request_data
    )


def test_changed_payment_rejected(
    request_data, previous
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    changed = replace(
        request_data,
        details=replace(
            request_data.details,
            source_amount=Decimal("101.0000"),
        ),
    )

    cursor.fetchall.return_value = [
        (previous[0], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [
        (False,),
        previous,
    ]

    with pytest.raises(
        QuoteConflict, match="details changed"
    ):
        validate_confirmation_lineage(
            cursor, changed
        )


def test_replacement_cannot_switch_transaction(
    request_data
):
    cursor = MagicMock()
    cursor.fetchall.return_value = []

    cursor.fetchall.return_value = [
        (uuid4(), uuid4(),
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]
    cursor.fetchone.side_effect = [(False,)]

    with pytest.raises(
        QuoteConflict, match="existing transaction"
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_reconfirmation_persists_new_event(
    request_data, previous
):
    connection = MagicMock()

    cursor = (
        connection.cursor.return_value
        .__enter__.return_value
    )

    created = NOW + timedelta(seconds=1)
    accepted = created + timedelta(seconds=10)

    quote = (
        request_data.quote_id,
        details_payload(request_data.details),
        uuid4(),
        "synthetic-pricing-v2",
        Decimal("0.74800000"),
        Decimal("74.8000"),
        Decimal("2.0000"),
        Decimal("102.0000"),
        created,
        created + timedelta(seconds=60),
        request_fingerprint(
            request_data.details,
            previous[0],
        ),
    )

    cursor.fetchall.return_value = [
        (previous[0], request_data.transaction_id,
         request_data.details.customer_id,
         request_data.details.product, 1)
    ]

    cursor.fetchone.side_effect = [
        None,
        quote, (request_data.quote_id,),
        (False,),
        previous,
        (accepted,),
        (accepted,),
    ]

    result = confirm_quote(
        connection, request_data
    )

    assert result.transaction_id == (
        request_data.transaction_id
    )

    assert result.quote_id == request_data.quote_id
    assert result.confirmed_at == accepted

    events = [
        call
        for call in cursor.execute.call_args_list
        if "INSERT INTO public.outbox_events"
        in call.args[0]
    ]

    assert len(events) == 1


def test_reconfirmation_replay_is_idempotent(
    request_data
):
    connection = MagicMock()

    cursor = (
        connection.cursor.return_value
        .__enter__.return_value
    )

    existing_id = uuid4()

    cursor.fetchone.return_value = (
        existing_id,
        request_data.operation_id,
        request_data.quote_id,
        request_data.transaction_id,
        NOW,
        request_data.fingerprint(),
    )

    result = confirm_quote(
        connection, request_data
    )

    assert result.confirmation_id == existing_id

    assert not any(
        "INSERT INTO public.outbox_events"
        in call.args[0]
        for call in cursor.execute.call_args_list
    )


def test_indirect_replacement_same_transaction(
    request_data, previous
):
    cursor = MagicMock()

    row = list(previous)

    # Direct predecessor is an unconfirmed intermediate.
    row[4] = uuid4()

    cursor.fetchall.return_value = [
        (
            previous[0],
            request_data.transaction_id,
            request_data.details.customer_id,
            request_data.details.product, 1,
        )
    ]

    cursor.fetchone.side_effect = [
        (False,),
        tuple(row),
    ]

    validate_confirmation_lineage(
        cursor, request_data
    )


def test_indirect_replacement_changed_transaction(
    request_data, previous
):
    cursor = MagicMock()

    cursor.fetchall.return_value = [
        (
            previous[0],
            uuid4(),
            request_data.details.customer_id,
            request_data.details.product, 1,
        )
    ]

    cursor.fetchone.side_effect = [(False,)]

    with pytest.raises(
        QuoteConflict,
        match="existing transaction",
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_indirect_replacement_stale_ancestor(
    request_data, previous
):
    cursor = MagicMock()

    cursor.fetchall.return_value = [
        (
            uuid4(),
            request_data.transaction_id,
            request_data.details.customer_id,
            request_data.details.product, 1,
        )
    ]

    cursor.fetchone.side_effect = [
        (False,),
        previous,
    ]

    with pytest.raises(
        QuoteConflict,
        match="latest confirmed",
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_multiple_ancestors_conflicting_transactions(
    request_data, previous
):
    cursor = MagicMock()

    cursor.fetchall.return_value = [
        (
            previous[0],
            request_data.transaction_id,
            request_data.details.customer_id,
            request_data.details.product, 1,
        ),
        (
            uuid4(),
            uuid4(),
            request_data.details.customer_id,
            request_data.details.product, 1,
        ),
    ]

    cursor.fetchone.side_effect = [(False,)]

    with pytest.raises(QuoteConflict):
        validate_confirmation_lineage(
            cursor, request_data
        )


@pytest.mark.parametrize("same_transaction", [True, False])
def test_confirmed_sibling_branch_rejected(
    request_data, same_transaction
):
    cursor = MagicMock()

    cursor.fetchone.side_effect = [(False,)]

    cursor.fetchall.return_value = [
        (
            uuid4(),
            request_data.transaction_id
            if same_transaction else uuid4(),
            request_data.details.customer_id,
            request_data.details.product,
            None,
        )
    ]

    with pytest.raises(
        QuoteConflict,
        match="Competing quotation branch",
    ):
        validate_confirmation_lineage(
            cursor, request_data
        )


def test_root_family_lock_uses_shared_identity(
    request_data
):
    from application.infrastructure.confirmation_repository import (
        acquire_family_lock,
    )

    root = uuid4()
    cursor = MagicMock()
    cursor.fetchone.return_value = (root,)

    sibling = replace(
        request_data,
        quote_id=uuid4(),
        operation_id=uuid4(),
        transaction_id=uuid4(),
    )

    acquire_family_lock(cursor, request_data)
    acquire_family_lock(cursor, sibling)

    locks = [
        call.args[1]
        for call in cursor.execute.call_args_list
        if "pg_advisory_xact_lock" in call.args[0]
    ]

    assert locks == [
        (f"fx-confirm-family:{root}",),
        (f"fx-confirm-family:{root}",),
    ]


def test_missing_family_root_fails_closed(request_data):
    from application.infrastructure.confirmation_repository import (
        acquire_family_lock,
    )

    cursor = MagicMock()
    cursor.fetchone.return_value = None

    with pytest.raises(
        QuoteConflict, match="root unavailable"
    ):
        acquire_family_lock(cursor, request_data)

    assert cursor.execute.call_count == 1
