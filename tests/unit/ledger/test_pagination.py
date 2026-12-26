import base64
import hashlib
import hmac
import json
import secrets

from datetime import datetime, timezone, timedelta
from uuid import UUID

import pytest

from application.domain.repository import PostingBoundary
from application.pagination import (
    CursorCodec,
    InvalidCursor,
    MAX_CURSOR_LENGTH,
)

CUSTOMER = UUID(int=1)
ACCOUNT = UUID(int=2)
JOURNAL = UUID(int=3)

BOUNDARY = PostingBoundary(
    posted_at=datetime(
        2026, 12, 25, 19, 30, 0, 123456,
        tzinfo=timezone.utc,
    ),
    journal_id=JOURNAL,
    line_number=1,
)


@pytest.fixture
def key():
    return secrets.token_bytes(32)


@pytest.fixture
def codec(key):
    return CursorCodec(key)


@pytest.fixture
def cursor(codec):
    return codec.encode(
        CUSTOMER, ACCOUNT, BOUNDARY
    )


def encode(raw):
    return base64.urlsafe_b64encode(
        raw
    ).rstrip(b"=").decode("ascii")


def decode(segment):
    return base64.urlsafe_b64decode(
        segment + "=" * (-len(segment) % 4)
    )


def signed_payload(payload, key):
    raw = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")

    signature = hmac.digest(
        key,
        b"resilience-sim:ledger:posting-history:v1\x00" + raw,
        hashlib.sha256,
    )

    return encode(raw) + "." + encode(signature)


def test_round_trip(codec, cursor):
    assert codec.decode(
        cursor, CUSTOMER, ACCOUNT
    ) == BOUNDARY


def test_cursor_length(cursor):
    assert len(cursor) <= MAX_CURSOR_LENGTH


def test_deterministic_encoding(codec, cursor):
    assert codec.encode(
        CUSTOMER, ACCOUNT, BOUNDARY
    ) == cursor


def test_timezone_normalization(codec):
    boundary = PostingBoundary(
        posted_at=BOUNDARY.posted_at.astimezone(
            timezone(timedelta(hours=-5))
        ),
        journal_id=JOURNAL,
        line_number=1,
    )

    token = codec.encode(
        CUSTOMER, ACCOUNT, boundary
    )

    result = codec.decode(
        token, CUSTOMER, ACCOUNT
    )

    assert result.posted_at == BOUNDARY.posted_at
    assert result.posted_at.utcoffset() == timedelta(0)


def test_cross_customer_reuse(codec, cursor):
    with pytest.raises(InvalidCursor):
        codec.decode(cursor, UUID(int=99), ACCOUNT)


def test_cross_account_reuse(codec, cursor):
    with pytest.raises(InvalidCursor):
        codec.decode(cursor, CUSTOMER, UUID(int=99))


def test_different_signing_key(cursor):
    other = CursorCodec(secrets.token_bytes(32))

    with pytest.raises(InvalidCursor):
        other.decode(cursor, CUSTOMER, ACCOUNT)


def test_modified_signature(codec, cursor):
    payload, signature = cursor.split(".")

    replacement = "A" if signature[0] != "A" else "B"

    tampered = (
        payload + "." + replacement + signature[1:]
    )

    with pytest.raises(InvalidCursor):
        codec.decode(tampered, CUSTOMER, ACCOUNT)


def test_modified_payload(codec, cursor):
    payload, signature = cursor.split(".")

    content = json.loads(decode(payload))
    content["l"] = 99

    raw = json.dumps(
        content,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()

    tampered = encode(raw) + "." + signature

    with pytest.raises(InvalidCursor):
        codec.decode(tampered, CUSTOMER, ACCOUNT)


@pytest.mark.parametrize(
    "value",
    [
        None, "", 1, True, b"cursor",
        ".", "abc", "a.b.c",
        "a=.b", "a+b.c",
        "a b.c", "x" * 513,
    ],
)
def test_malformed_cursors(codec, value):
    with pytest.raises(InvalidCursor):
        codec.decode(value, CUSTOMER, ACCOUNT)


@pytest.mark.parametrize(
    "field,value",
    [
        ("v", 2),
        ("v", True),
        ("v", "1"),
        ("l", 0),
        ("l", -1),
        ("l", True),
        ("l", 2147483648),
        ("l", "1"),
        ("j", "invalid"),
        ("t", "invalid"),
        ("t", "2026-12-25T19:30:00"),
        ("c", str(UUID(int=99))),
        ("a", str(UUID(int=99))),
    ],
)
def test_invalid_authenticated_payload(
    codec, cursor, key, field, value
):
    payload = json.loads(
        decode(cursor.split(".")[0])
    )

    payload[field] = value

    token = signed_payload(payload, key)

    with pytest.raises(InvalidCursor):
        codec.decode(token, CUSTOMER, ACCOUNT)


def test_unexpected_payload_field(codec, cursor, key):
    payload = json.loads(
        decode(cursor.split(".")[0])
    )

    payload["extra"] = "unexpected"

    with pytest.raises(InvalidCursor):
        codec.decode(
            signed_payload(payload, key),
            CUSTOMER,
            ACCOUNT,
        )


def test_missing_payload_field(codec, cursor, key):
    payload = json.loads(
        decode(cursor.split(".")[0])
    )

    del payload["j"]

    with pytest.raises(InvalidCursor):
        codec.decode(
            signed_payload(payload, key),
            CUSTOMER,
            ACCOUNT,
        )


@pytest.mark.parametrize(
    "key",
    [None, b"", b"x" * 31, "not-bytes", 1],
)
def test_invalid_signing_key(key):
    with pytest.raises(ValueError):
        CursorCodec(key)


@pytest.mark.parametrize(
    "customer,account,boundary",
    [
        (None, ACCOUNT, BOUNDARY),
        (CUSTOMER, None, BOUNDARY),
        (CUSTOMER, ACCOUNT, None),
    ],
)
def test_invalid_encode_inputs(
    codec, customer, account, boundary
):
    with pytest.raises(InvalidCursor):
        codec.encode(customer, account, boundary)


def test_generic_error_message(codec, cursor):
    with pytest.raises(
        InvalidCursor,
        match="^Invalid pagination cursor$",
    ):
        codec.decode(cursor, UUID(int=99), ACCOUNT)
