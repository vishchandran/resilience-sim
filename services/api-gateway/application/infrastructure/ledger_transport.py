"""Restricted HTTPS transport for customer ledger reads."""

import http.client
import json
import re
import ssl

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from uuid import UUID


MAX_RESPONSE_BYTES = 262144
SOCKET_TIMEOUT_SECONDS = 3

CORRELATION_ID = re.compile(
    r"[A-Za-z0-9._-]{1,128}"
)

BEARER_TOKEN = re.compile(
    r"Bearer [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    re.IGNORECASE,
)

ACCOUNT_PATH = "/api/v1/accounts"

ALLOWED_STATUSES = frozenset({
    200, 400, 401, 403, 404, 422,
    429, 500, 503, 504,
})



def reject_duplicate_keys(pairs):
    document = {}
    for key, value in pairs:
        if key in document:
            raise ValueError("Duplicate JSON key")
        document[key] = value
    return document


def reject_nonfinite(value):
    raise ValueError("Non-finite JSON value")


class UpstreamUnavailable(RuntimeError):
    """Trusted upstream could not be reached or validated."""


class UpstreamTimeout(RuntimeError):
    """Upstream socket operation exceeded its timeout."""


@dataclass(frozen=True)
class LedgerResponse:
    status: int
    payload: dict
    retry_after: str | None = None


def required_file(value):
    if not value:
        raise ValueError("TLS credential file required")

    path = Path(value)

    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("TLS credential file unavailable")

    return str(path)


def build_target(operation, account_id=None, query=()):
    if operation == "accounts":
        if account_id is not None or query:
            raise ValueError("Invalid account-list request")

        return ACCOUNT_PATH

    if operation not in ("balance", "transactions"):
        raise ValueError("Unapproved ledger operation")

    if not isinstance(account_id, UUID):
        raise ValueError("Invalid account identifier")

    target = f"{ACCOUNT_PATH}/{account_id}/{operation}"

    if operation == "balance":
        if query:
            raise ValueError("Unexpected balance query")

        return target

    pairs = tuple(query)
    seen = set()

    for name, value in pairs:
        if name not in ("limit", "cursor") or name in seen:
            raise ValueError("Invalid history query")

        seen.add(name)

        if not isinstance(value, str):
            raise ValueError("Invalid query value")

        if name == "limit":
            if not re.fullmatch(r"[0-9]{1,3}", value):
                raise ValueError("Invalid history limit")

            if not 1 <= int(value) <= 100:
                raise ValueError("Invalid history limit")

        if name == "cursor":
            if not 1 <= len(value) <= 512:
                raise ValueError("Invalid history cursor")

    if pairs:
        target += "?" + urlencode(pairs)

    return target


class LedgerTransport:
    def __init__(
        self,
        origin,
        ca_file,
        client_cert,
        client_key,
    ):
        parsed = urlsplit(origin)

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or any(character.isspace() for character in origin)
        ):
            raise ValueError("Trusted HTTPS ledger origin required")

        self._host = parsed.hostname
        self._port = parsed.port or 443

        if not 1 <= self._port <= 65535:
            raise ValueError("Invalid ledger port")

        self._context = ssl.create_default_context(
            cafile=required_file(ca_file)
        )

        self._context.minimum_version = ssl.TLSVersion.TLSv1_2

        self._context.load_cert_chain(
            certfile=required_file(client_cert),
            keyfile=required_file(client_key),
        )

    def get(
        self,
        operation,
        authorization,
        correlation_id,
        account_id=None,
        query=(),
    ):
        target = build_target(
            operation,
            account_id,
            query,
        )

        if (
            not isinstance(authorization, str)
            or len(authorization) > 8199
            or not BEARER_TOKEN.fullmatch(authorization)
        ):
            raise ValueError("Invalid bearer credentials")

        if (
            not isinstance(correlation_id, str)
            or not CORRELATION_ID.fullmatch(correlation_id)
        ):
            raise ValueError("Invalid correlation identifier")

        connection = http.client.HTTPSConnection(
            self._host,
            self._port,
            timeout=SOCKET_TIMEOUT_SECONDS,
            context=self._context,
        )

        try:
            connection.request(
                "GET",
                target,
                headers={
                    "Authorization": authorization,
                    "X-Correlation-ID": correlation_id,
                    "Accept": "application/json, application/problem+json",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )

            response = connection.getresponse()

            response_ids = response.headers.get_all(
                "X-Correlation-ID", []
            )

            if response_ids != [correlation_id]:
                raise UpstreamUnavailable(
                    "Invalid upstream correlation identifier"
                )

            if response.status not in ALLOWED_STATUSES:
                raise UpstreamUnavailable(
                    "Unexpected upstream status"
                )

            if operation == "accounts" and response.status == 404:
                raise UpstreamUnavailable(
                    "Unexpected account-list status"
                )

            content_type = response.getheader(
                "Content-Type", ""
            ).split(";")[0].strip().lower()

            expected_type = (
                "application/json"
                if response.status == 200
                else "application/problem+json"
            )

            if content_type != expected_type:
                raise UpstreamUnavailable(
                    "Unexpected upstream content type"
                )

            encoding = response.getheader(
                "Content-Encoding", "identity"
            ).strip().lower()

            if encoding != "identity":
                raise UpstreamUnavailable(
                    "Unexpected upstream encoding"
                )

            payload = response.read(MAX_RESPONSE_BYTES + 1)

            if len(payload) > MAX_RESPONSE_BYTES:
                raise UpstreamUnavailable(
                    "Upstream response exceeds limit"
                )

            document = json.loads(
                payload,
                object_pairs_hook=reject_duplicate_keys,
                parse_constant=reject_nonfinite,
            )

            if not isinstance(document, dict):
                raise UpstreamUnavailable(
                    "Unexpected upstream response"
                )

            retry_after = None

            if response.status in (429, 503):
                value = response.getheader("Retry-After")

                if value and re.fullmatch(r"[0-9]{1,5}", value):
                    retry_after = value

            return LedgerResponse(
                status=response.status,
                payload=document,
                retry_after=retry_after,
            )

        except TimeoutError:
            raise UpstreamTimeout(
                "Ledger request timed out"
            ) from None

        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            RecursionError,
        ):
            raise UpstreamUnavailable(
                "Ledger upstream unavailable"
            ) from None

        finally:
            connection.close()
