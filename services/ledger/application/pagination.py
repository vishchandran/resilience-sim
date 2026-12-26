"""Authenticated, customer-scoped posting history cursors."""

import base64
import binascii
import hashlib
import hmac
import json
import re

from datetime import datetime, timezone
from uuid import UUID

from .domain.repository import PostingBoundary


MAX_CURSOR_LENGTH = 512
ORDERING_VERSION = 1

_CONTEXT = b"resilience-sim:ledger:posting-history:v1\x00"

_FIELDS = {
    "v", "c", "a", "t", "j", "l",
}

_SEGMENT = re.compile(r"^[A-Za-z0-9_-]+$")


class InvalidCursor(ValueError):
    """Invalid or unauthorized pagination cursor."""

    def __init__(self):
        super().__init__("Invalid pagination cursor")


def _encode(raw):
    return base64.urlsafe_b64encode(
        raw
    ).rstrip(b"=").decode("ascii")


def _decode(segment):
    if not _SEGMENT.fullmatch(segment):
        raise InvalidCursor()

    try:
        raw = base64.b64decode(
            segment + "=" * (-len(segment) % 4),
            altchars=b"-_",
            validate=True,
        )
    except (ValueError, binascii.Error):
        raise InvalidCursor() from None

    if _encode(raw) != segment:
        raise InvalidCursor()

    return raw


def _timestamp(value):
    if not isinstance(value, datetime):
        raise InvalidCursor()

    if value.utcoffset() is None:
        raise InvalidCursor()

    return value.astimezone(
        timezone.utc
    ).isoformat(timespec="microseconds")


def _canonical(payload):
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise InvalidCursor()

        result[key] = value

    return result


class CursorCodec:
    """Encode and validate signed posting boundaries."""

    def __init__(self, signing_key):
        if (
            not isinstance(signing_key, bytes)
            or len(signing_key) < 32
        ):
            raise ValueError(
                "Cursor signing key must contain at least 32 bytes"
            )

        self._signing_key = signing_key

    def _sign(self, raw):
        return hmac.digest(
            self._signing_key,
            _CONTEXT + raw,
            hashlib.sha256,
        )

    def encode(
        self,
        customer_id,
        account_id,
        boundary,
    ):
        if not isinstance(customer_id, UUID):
            raise InvalidCursor()

        if not isinstance(account_id, UUID):
            raise InvalidCursor()

        if not isinstance(boundary, PostingBoundary):
            raise InvalidCursor()

        payload = {
            "v": ORDERING_VERSION,
            "c": str(customer_id),
            "a": str(account_id),
            "t": _timestamp(boundary.posted_at),
            "j": str(boundary.journal_id),
            "l": boundary.line_number,
        }

        raw = _canonical(payload)

        cursor = (
            _encode(raw)
            + "."
            + _encode(self._sign(raw))
        )

        if len(cursor) > MAX_CURSOR_LENGTH:
            raise InvalidCursor()

        return cursor

    def decode(
        self,
        cursor,
        customer_id,
        account_id,
    ):
        if not isinstance(customer_id, UUID):
            raise InvalidCursor()

        if not isinstance(account_id, UUID):
            raise InvalidCursor()

        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > MAX_CURSOR_LENGTH
        ):
            raise InvalidCursor()

        parts = cursor.split(".")

        if len(parts) != 2:
            raise InvalidCursor()

        raw = _decode(parts[0])
        signature = _decode(parts[1])

        if len(signature) != 32:
            raise InvalidCursor()

        if not hmac.compare_digest(
            signature,
            self._sign(raw),
        ):
            raise InvalidCursor()

        try:
            payload = json.loads(
                raw.decode("ascii"),
                object_pairs_hook=_unique_object,
            )

            if not isinstance(payload, dict):
                raise InvalidCursor()

            if set(payload) != _FIELDS:
                raise InvalidCursor()

            if _canonical(payload) != raw:
                raise InvalidCursor()

            if (
                type(payload["v"]) is not int
                or payload["v"] != ORDERING_VERSION
            ):
                raise InvalidCursor()

            if payload["c"] != str(customer_id):
                raise InvalidCursor()

            if payload["a"] != str(account_id):
                raise InvalidCursor()

            if type(payload["l"]) is not int:
                raise InvalidCursor()

            posted_at = datetime.fromisoformat(
                payload["t"]
            )

            if _timestamp(posted_at) != payload["t"]:
                raise InvalidCursor()

            journal_id = UUID(payload["j"])

            if str(journal_id) != payload["j"]:
                raise InvalidCursor()

            return PostingBoundary(
                posted_at=posted_at,
                journal_id=journal_id,
                line_number=payload["l"],
            )

        except (
            ValueError,
            TypeError,
            AttributeError,
            OverflowError,
        ):
            raise InvalidCursor() from None
