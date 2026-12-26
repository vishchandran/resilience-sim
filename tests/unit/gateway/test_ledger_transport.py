import json
import ssl

from unittest.mock import Mock, patch
from uuid import UUID

import pytest

from application.infrastructure.ledger_transport import (
    LedgerTransport,
    LedgerResponse,
    UpstreamUnavailable,
    UpstreamTimeout,
    MAX_RESPONSE_BYTES,
    build_target,
)


ACCOUNT = UUID(int=1)
AUTHORIZATION = "Bearer header.payload.signature"
CORRELATION = "synthetic-correlation-001"


@pytest.fixture
def tls_files(tmp_path):
    files = []

    for name in ("ca.pem", "client.pem", "client.key"):
        path = tmp_path / name
        path.write_text("synthetic TLS fixture")
        files.append(str(path))

    return files


@pytest.fixture
def context():
    return Mock()


@pytest.fixture
def transport(tls_files, context):
    with patch(
        "ssl.create_default_context",
        return_value=context,
    ):
        return LedgerTransport(
            "https://ledger.test:8443",
            *tls_files,
        )


@pytest.fixture
def upstream():
    connection = Mock()
    response = connection.getresponse.return_value

    response.status = 200

    response.getheader.side_effect = (
        lambda name, default=None: {
            "Content-Type": "application/json",
        }.get(name, default)
    )

    response.read.return_value = b'{"accounts":[]}'

    with patch(
        "http.client.HTTPSConnection",
        return_value=connection,
    ) as factory:
        response.headers.get_all.return_value = [CORRELATION]
        yield factory, connection, response


def test_tls_configuration(
    transport, context, tls_files
):
    assert context.minimum_version == ssl.TLSVersion.TLSv1_2

    context.load_cert_chain.assert_called_once_with(
        certfile=tls_files[1],
        keyfile=tls_files[2],
    )


@pytest.mark.parametrize(
    "origin",
    [
        "http://ledger.test",
        "https://ledger.test/path",
        "https://ledger.test?target=other",
        "https://ledger.test#fragment",
        "https://user:password@ledger.test",
        "https://",
        "https://ledger.test:65536",
        "https://ledger.test:abc",
        "https://ledger.test ",
    ],
)
def test_invalid_origin(origin, tls_files):
    with pytest.raises(ValueError):
        LedgerTransport(origin, *tls_files)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_missing_tls_file(
    index, tls_files, context
):
    tls_files[index] = "/nonexistent/synthetic.pem"

    with patch(
        "ssl.create_default_context",
        return_value=context,
    ):
        with pytest.raises(ValueError):
            LedgerTransport(
                "https://ledger.test",
                *tls_files,
            )


def test_account_list_target():
    assert build_target("accounts") == "/api/v1/accounts"


def test_balance_target():
    assert build_target("balance", ACCOUNT) == (
        f"/api/v1/accounts/{ACCOUNT}/balance"
    )


def test_history_target():
    assert build_target(
        "transactions",
        ACCOUNT,
        (("limit", "25"), ("cursor", "abc.def")),
    ) == (
        f"/api/v1/accounts/{ACCOUNT}/transactions"
        "?limit=25&cursor=abc.def"
    )


def test_query_cannot_inject_another_parameter():
    target = build_target(
        "transactions",
        ACCOUNT,
        (("cursor", "abc&limit=100"),),
    )

    assert target.endswith("cursor=abc%26limit%3D100")


@pytest.mark.parametrize(
    "operation",
    [
        "payments",
        "https://other.test",
        "../health",
        "/health/ready",
        "wire",
        "gmt",
    ],
)
def test_unapproved_operation(operation):
    with pytest.raises(ValueError):
        build_target(operation, ACCOUNT)


@pytest.mark.parametrize(
    "query",
    [
        (("limit", "0"),),
        (("limit", "101"),),
        (("limit", "abc"),),
        (("limit", "2"), ("limit", "3")),
        (("customer_id", "other"),),
        (("cursor", ""),),
        (("cursor", "x" * 513),),
    ],
)
def test_invalid_history_query(query):
    with pytest.raises(ValueError):
        build_target("transactions", ACCOUNT, query)


def test_account_list_rejects_query():
    with pytest.raises(ValueError):
        build_target("accounts", query=(("limit", "1"),))


def test_balance_rejects_query():
    with pytest.raises(ValueError):
        build_target("balance", ACCOUNT, (("limit", "1"),))


def test_path_injection_rejected():
    with pytest.raises(ValueError):
        build_target("balance", "../../health")


def test_successful_forwarding(transport, upstream):
    factory, connection, response = upstream

    result = transport.get(
        "accounts", AUTHORIZATION, CORRELATION
    )

    assert result == LedgerResponse(
        200, {"accounts": []}
    )

    factory.assert_called_once()

    assert factory.call_args.args == (
        "ledger.test", 8443
    )

    assert factory.call_args.kwargs["timeout"] == 3

    connection.request.assert_called_once_with(
        "GET",
        "/api/v1/accounts",
        headers={
            "Authorization": AUTHORIZATION,
            "X-Correlation-ID": CORRELATION,
            "Accept": "application/json, application/problem+json",
            "Accept-Encoding": "identity",
            "Connection": "close",
        },
    )

    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "authorization",
    [
        "",
        "Basic synthetic",
        "Bearer token",
        "Bearer header.payload.signature\r\nX-Injected: true",
        "Bearer " + "a" * 8193,
    ],
)
def test_invalid_authorization(
    transport, upstream, authorization
):
    factory, _, _ = upstream

    with pytest.raises(ValueError):
        transport.get(
            "accounts", authorization, CORRELATION
        )

    factory.assert_not_called()


@pytest.mark.parametrize(
    "correlation",
    ["", "a" * 129, "bad\r\nheader", "bad value"],
)
def test_invalid_correlation(
    transport, upstream, correlation
):
    factory, _, _ = upstream

    with pytest.raises(ValueError):
        transport.get(
            "accounts", AUTHORIZATION, correlation
        )

    factory.assert_not_called()


@pytest.mark.parametrize(
    "status",
    [201, 204, 301, 302, 307, 308, 418, 502],
)
def test_unexpected_status(
    transport, upstream, status
):
    _, connection, response = upstream
    response.status = status

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.request.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "payload",
    [
        b"not-json",
        b"[]",
        b"null",
        b"x" * (MAX_RESPONSE_BYTES + 1),
    ],
)
def test_invalid_response(
    transport, upstream, payload
):
    _, connection, response = upstream
    response.read.return_value = payload

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.close.assert_called_once()


def test_unexpected_content_type(transport, upstream):
    _, _, response = upstream
    response.getheader.side_effect = (
        lambda name, default=None: {
            "Content-Type": "text/html",
        }.get(name, default)
    )

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )


def test_unexpected_content_encoding(
    transport, upstream
):
    _, _, response = upstream

    response.getheader.side_effect = (
        lambda name, default=None: {
            "Content-Type": "application/json",
            "Content-Encoding": "gzip",
        }.get(name, default)
    )

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )


def test_timeout(transport, upstream):
    _, connection, _ = upstream
    connection.getresponse.side_effect = TimeoutError()

    with pytest.raises(UpstreamTimeout):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.request.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "error",
    [
        ConnectionRefusedError(),
        ssl.SSLCertVerificationError(),
        http_error := OSError("synthetic network error"),
    ],
)
def test_network_failure(
    transport, upstream, error
):
    _, connection, _ = upstream
    connection.request.side_effect = error

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.request.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize("status", [429, 503])
def test_retry_after(transport, upstream, status):
    _, _, response = upstream
    response.status = status

    response.getheader.side_effect = (
        lambda name, default=None: {
            "Content-Type": "application/problem+json",
            "Retry-After": "5",
        }.get(name, default)
    )

    response.read.return_value = json.dumps({
        "status": status,
        "code": "SYNTHETIC",
    }).encode()

    result = transport.get(
        "accounts", AUTHORIZATION, CORRELATION
    )

    assert result.status == status
    assert result.retry_after == "5"


def test_account_list_unexpected_404(
    transport, upstream
):
    _, _, response = upstream
    response.status = 404

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )


@pytest.mark.parametrize(
    "identifiers",
    [
        [],
        ["different-correlation"],
        [CORRELATION, CORRELATION],
        [CORRELATION, "different-correlation"],
    ],
)
def test_invalid_upstream_correlation(
    transport, upstream, identifiers
):
    _, connection, response = upstream
    response.headers.get_all.return_value = identifiers

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "payload",
    [
        b'{"accounts":[],"accounts":[]}',
        b'{"nested":{"id":1,"id":2}}',
        b'{"value":NaN}',
        b'{"value":Infinity}',
        b'{"value":-Infinity}',
    ],
)
def test_strict_upstream_json(
    transport, upstream, payload
):
    _, connection, response = upstream
    response.read.return_value = payload

    with pytest.raises(UpstreamUnavailable):
        transport.get(
            "accounts", AUTHORIZATION, CORRELATION
        )

    connection.close.assert_called_once()
