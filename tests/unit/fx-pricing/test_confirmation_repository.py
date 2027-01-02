from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.domain.quotation import (
    PaymentDetails,
    QuoteExpired,
    QuoteMismatch,
)

from application.infrastructure.quote_repository import (
    QuoteConflict,
    details_payload,
    request_fingerprint,
)

from application.infrastructure.confirmation_repository import (
    ConfirmationRequest,
    confirm_quote,
)


NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def request_data():
    details = PaymentDetails(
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
    )

    return ConfirmationRequest(
        operation_id=uuid4(),
        quote_id=uuid4(),
        transaction_id=uuid4(),
        details=details,
        confirmed=True,
    )


@pytest.fixture
def db():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = []

    return connection, cursor


def quote_row(request_data):
    return (
        request_data.quote_id,
        details_payload(request_data.details),
        uuid4(),
        "synthetic-pricing-v1",
        Decimal("0.75000000"),
        Decimal("75.0000"),
        Decimal("2.0000"),
        Decimal("102.0000"),
        NOW,
        NOW + timedelta(seconds=60),
        request_fingerprint(request_data.details),
    )


def confirmation_row(request_data):
    return (
        uuid4(),
        request_data.operation_id,
        request_data.quote_id,
        request_data.transaction_id,
        NOW + timedelta(seconds=59),
        request_data.fingerprint(),
    )


def test_confirm_before_expiry(db, request_data):
    connection, cursor = db

    accepted = NOW + timedelta(seconds=59)

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (accepted,),
        (accepted,),
    ]

    result = confirm_quote(connection, request_data)

    assert result.quote_id == request_data.quote_id
    assert result.transaction_id == request_data.transaction_id
    assert result.confirmed_at == accepted


def test_exact_expiry(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW + timedelta(seconds=60),),
    ]

    with pytest.raises(QuoteExpired):
        confirm_quote(connection, request_data)


def test_expiry_after_initial_validation(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW + timedelta(seconds=59),),
        None,
        None,
        (False,),
        None,
        (NOW + timedelta(seconds=60),),
    ]

    with pytest.raises(QuoteExpired):
        confirm_quote(connection, request_data)


def test_replay_before_expiry_check(db, request_data):
    connection, cursor = db

    existing = confirmation_row(request_data)

    cursor.fetchone.return_value = existing

    result = confirm_quote(connection, request_data)

    assert result.confirmation_id == existing[0]

    assert cursor.execute.call_count == 4


def test_changed_transaction_replay(db, request_data):
    connection, cursor = db

    cursor.fetchone.return_value = confirmation_row(
        request_data
    )

    changed = replace(
        request_data,
        transaction_id=uuid4(),
    )

    with pytest.raises(QuoteConflict):
        confirm_quote(connection, changed)


def test_changed_quote_replay(db, request_data):
    connection, cursor = db

    cursor.fetchone.return_value = confirmation_row(
        request_data
    )

    with pytest.raises(QuoteConflict):
        confirm_quote(
            connection,
            replace(request_data, quote_id=uuid4()),
        )


def test_changed_payment_replay(db, request_data):
    connection, cursor = db

    cursor.fetchone.return_value = confirmation_row(
        request_data
    )

    changed = replace(
        request_data,
        details=replace(
            request_data.details,
            beneficiary_account="OTHER-001",
        ),
    )

    with pytest.raises(QuoteConflict):
        confirm_quote(connection, changed)


def test_changed_payment_new_confirmation(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
    ]

    changed = replace(
        request_data,
        details=replace(
            request_data.details,
            source_amount=Decimal("101.0000"),
        ),
    )

    with pytest.raises(QuoteMismatch):
        confirm_quote(connection, changed)


def test_missing_quote(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        None,
    ]

    with pytest.raises(QuoteMismatch):
        confirm_quote(connection, request_data)


def test_already_confirmed(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (True,),
    ]

    with pytest.raises(QuoteConflict):
        confirm_quote(connection, request_data)


@pytest.mark.parametrize(
    "value", [False, None, 1, "true"]
)
def test_explicit_confirmation(request_data, value):
    with pytest.raises(QuoteMismatch):
        replace(request_data, confirmed=value)


def test_invalid_operation_id(request_data):
    with pytest.raises(ValueError):
        replace(request_data, operation_id="invalid")


def test_invalid_transaction_id(request_data):
    with pytest.raises(ValueError):
        replace(request_data, transaction_id="invalid")


def test_database_conflict(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
        None,
        None,
        (True,),
    ]

    with pytest.raises(QuoteConflict):
        confirm_quote(connection, request_data)


def test_concurrent_identical_operation_replay(
    db, request_data
):
    connection, cursor = db

    existing = confirmation_row(request_data)

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
        None,
        existing,
    ]

    result = confirm_quote(connection, request_data)

    assert result.confirmation_id == existing[0]


def test_database_timestamp_guard(db, request_data):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
        (NOW,),
    ]

    confirm_quote(connection, request_data)

    sql = next(
        call.args[0]
        for call in cursor.execute.call_args_list
        if "INSERT INTO public.quote_confirmations"
        in call.args[0]
    )

    assert "clock_timestamp()" in sql
    assert "c.accepted_at < q.expires_at" in sql
    assert "RETURNING confirmed_at" in sql


def test_confirmation_creates_one_outbox_event(
    db, request_data
):
    import json

    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
        (NOW,),
    ]

    result = confirm_quote(connection, request_data)

    writes = [
        call
        for call in cursor.execute.call_args_list
        if "INSERT INTO public.outbox_events"
        in call.args[0]
    ]

    assert len(writes) == 1

    event_id, aggregate_id, event_type, raw = (
        writes[0].args[1]
    )

    payload = json.loads(raw)

    assert aggregate_id == request_data.quote_id
    assert event_type == "fx.quote.confirmed.v1"
    assert payload["event_id"] == str(event_id)
    assert payload["confirmation_id"] == str(
        result.confirmation_id
    )
    assert payload["transaction_id"] == str(
        request_data.transaction_id
    )
    assert payload["exchange_rate"] == "0.75000000"
    assert payload["source_amount"] == "100.0000"
    assert payload["target_amount"] == "75.0000"
    assert payload["fee_amount"] == "2.0000"
    assert payload["total_debit_amount"] == "102.0000"
    assert payload["payment_fingerprint"] == (
        request_data.details.fingerprint()
    )

    assert "beneficiary_name" not in payload
    assert "beneficiary_account" not in payload
    assert "beneficiary_address" not in payload


def test_confirmation_replay_does_not_emit_event(
    db, request_data
):
    connection, cursor = db

    cursor.fetchone.return_value = confirmation_row(
        request_data
    )

    confirm_quote(connection, request_data)

    assert not any(
        "INSERT INTO public.outbox_events"
        in call.args[0]
        for call in cursor.execute.call_args_list
    )


def test_expired_confirmation_does_not_emit_event(
    db, request_data
):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW + timedelta(seconds=60),),
    ]

    with pytest.raises(QuoteExpired):
        confirm_quote(connection, request_data)

    assert not any(
        "INSERT INTO public.outbox_events"
        in call.args[0]
        for call in cursor.execute.call_args_list
    )


def test_outbox_failure_propagates_to_transaction(
    db, request_data
):
    connection, cursor = db

    cursor.fetchone.side_effect = [
        None,
        quote_row(request_data), (request_data.quote_id,),
        (False,),
        None,
        (NOW,),
        (NOW,),
    ]

    def execute(sql, parameters=None):
        if "INSERT INTO public.outbox_events" in sql:
            raise RuntimeError("Injected outbox failure")

    cursor.execute.side_effect = execute

    with pytest.raises(
        RuntimeError, match="Injected outbox failure"
    ):
        confirm_quote(connection, request_data)

    assert (
        connection.__exit__.call_args.args[0]
        is RuntimeError
    )


def test_event_identity_is_deterministic():
    from application.infrastructure.outbox_repository import (
        confirmation_event_id,
    )

    confirmation_id = uuid4()

    assert confirmation_event_id(
        confirmation_id
    ) == confirmation_event_id(
        confirmation_id
    )

    assert confirmation_event_id(
        confirmation_id
    ) != confirmation_event_id(uuid4())


def test_outbox_rejects_mismatched_quote(
    db, request_data
):
    from application.infrastructure.outbox_repository import (
        record_confirmation_event,
    )

    from application.infrastructure.quote_repository import (
        restore_quote,
    )

    from application.infrastructure.confirmation_repository import (
        Confirmation,
    )

    _, cursor = db

    quote = restore_quote(quote_row(request_data))

    confirmation = Confirmation(
        confirmation_id=uuid4(),
        operation_id=request_data.operation_id,
        quote_id=uuid4(),
        transaction_id=request_data.transaction_id,
        confirmed_at=NOW,
    )

    with pytest.raises(ValueError):
        record_confirmation_event(
            cursor, confirmation, quote
        )

    cursor.execute.assert_not_called()
