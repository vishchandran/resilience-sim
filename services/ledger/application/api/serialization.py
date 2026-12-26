"""Serialize ledger application results to approved API payloads."""

from datetime import timezone

from ..domain.accounts import format_money


def serialize_timestamp(value):
    if value.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")

    return value.astimezone(
        timezone.utc
    ).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def serialize_account(account):
    return {
        "account_id": str(account.account_id),
        "currency": account.currency,
        "status": account.status.value,
    }


def serialize_account_list(accounts):
    return {
        "accounts": [
            serialize_account(account)
            for account in accounts
        ],
    }


def serialize_balance(balance):
    return {
        "account_id": str(balance.account_id),
        "currency": balance.currency,
        "posted_balance": format_money(
            balance.posted_balance
        ),
        "reserved_balance": format_money(
            balance.reserved_balance
        ),
        "available_balance": format_money(
            balance.available_balance
        ),
        "as_of": serialize_timestamp(
            balance.as_of
        ),
    }


def serialize_posting(posting):
    return {
        "posting_id": posting.posting_id,
        "journal_id": str(posting.journal_id),
        "transaction_id": (
            str(posting.transaction_id)
            if posting.transaction_id is not None
            else None
        ),
        "direction": posting.direction.value,
        "amount": format_money(posting.amount),
        "currency": posting.currency,
        "posted_at": serialize_timestamp(
            posting.posted_at
        ),
    }


def serialize_history(
    page,
    customer_id,
    account_id,
    cursor_codec,
):
    cursor = None

    if page.next_boundary is not None:
        cursor = cursor_codec.encode(
            customer_id,
            account_id,
            page.next_boundary,
        )

    return {
        "postings": [
            serialize_posting(posting)
            for posting in page.postings
        ],
        "next_cursor": cursor,
    }
