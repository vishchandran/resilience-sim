"""Lightweight validation of trusted ledger responses."""

import re

from datetime import datetime
from decimal import Decimal, localcontext
from uuid import UUID


MONEY = re.compile(r"-?[0-9]{1,16}\.[0-9]{4}")
CURRENCY = re.compile(r"[A-Z]{3}")
CURSOR = re.compile(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
TIMESTAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}T"
    r"\d{2}:\d{2}:\d{2}"
    r"(?:\.\d{1,6})?Z"
)


class InvalidUpstreamResponse(ValueError):
    """Upstream response violates the banking boundary."""


def require(condition):
    if not condition:
        raise InvalidUpstreamResponse(
            "Invalid ledger response"
        )


def fields(value, required, optional=()):
    require(isinstance(value, dict))
    require(set(required) <= set(value))
    require(
        set(value) <= set(required) | set(optional)
    )


def identifier(value):
    require(isinstance(value, str))

    try:
        result = UUID(value)
    except (ValueError, TypeError):
        raise InvalidUpstreamResponse(
            "Invalid ledger identifier"
        ) from None

    require(str(result) == value)
    return result


def currency(value):
    require(
        isinstance(value, str)
        and CURRENCY.fullmatch(value) is not None
    )


def money(value):
    require(
        isinstance(value, str)
        and MONEY.fullmatch(value) is not None
    )

    return Decimal(value)


def timestamp(value):
    require(
        isinstance(value, str)
        and TIMESTAMP.fullmatch(value) is not None
    )

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError:
        raise InvalidUpstreamResponse(
            "Invalid ledger timestamp"
        ) from None


def validate_accounts(payload):
    fields(payload, ("accounts",))
    accounts = payload["accounts"]

    require(isinstance(accounts, list))

    seen = set()

    for account in accounts:
        fields(
            account,
            ("account_id", "currency", "status"),
        )

        account_id = identifier(account["account_id"])

        require(account_id not in seen)
        seen.add(account_id)

        currency(account["currency"])

        require(
            account["status"] in (
                "ACTIVE", "BLOCKED", "CLOSED",
            )
        )


def validate_balance(payload, account_id):
    fields(
        payload,
        (
            "account_id",
            "currency",
            "posted_balance",
            "reserved_balance",
            "available_balance",
            "as_of",
        ),
    )

    require(
        identifier(payload["account_id"]) == account_id
    )

    currency(payload["currency"])

    posted = money(payload["posted_balance"])
    reserved = money(payload["reserved_balance"])
    available = money(payload["available_balance"])

    require(reserved >= 0)

    with localcontext() as context:
        context.prec = 40
        require(posted - reserved == available)

    timestamp(payload["as_of"])


def validate_history(payload, limit):
    fields(payload, ("postings", "next_cursor"))

    postings = payload["postings"]

    require(isinstance(postings, list))
    require(len(postings) <= limit)

    seen = set()
    previous = None

    for posting in postings:
        fields(
            posting,
            (
                "posting_id",
                "journal_id",
                "direction",
                "amount",
                "currency",
                "posted_at",
            ),
            ("transaction_id",),
        )

        journal = identifier(posting["journal_id"])

        posting_id = posting["posting_id"]

        require(isinstance(posting_id, str))

        prefix, separator, line = posting_id.partition(":")

        require(separator == ":")
        require(prefix == str(journal))

        require(
            re.fullmatch(r"[1-9][0-9]{0,9}", line)
            is not None
        )

        line_number = int(line)

        require(line_number <= 2147483647)
        require(posting_id not in seen)

        seen.add(posting_id)

        transaction_id = posting.get("transaction_id")

        if transaction_id is not None:
            identifier(transaction_id)

        require(
            posting["direction"] in ("DEBIT", "CREDIT")
        )

        require(money(posting["amount"]) > 0)

        currency(posting["currency"])

        key = (
            timestamp(posting["posted_at"]),
            journal,
            line_number,
        )

        if previous is not None:
            require(previous > key)

        previous = key

    cursor = payload["next_cursor"]

    if cursor is not None:
        require(len(postings) == limit)

        require(
            isinstance(cursor, str)
            and 1 <= len(cursor) <= 512
            and CURSOR.fullmatch(cursor) is not None
        )


def validate_success(
    operation, payload, account_id=None, query=()
):
    if operation == "accounts":
        validate_accounts(payload)

    elif operation == "balance":
        validate_balance(payload, account_id)

    elif operation == "transactions":
        limit = int(dict(query).get("limit", "25"))
        validate_history(payload, limit)

    else:
        raise InvalidUpstreamResponse(
            "Unapproved ledger operation"
        )
