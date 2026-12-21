import http.client
import ssl
import time
from pathlib import Path


GMT = "gmt-01.ca.dev.resilience.internal"
GATEWAY = "gateway-01.ca.dev.resilience.internal"

ROOT = "/run/tls/root-ca.crt"


def context_for(identity=None, trust=ROOT):
    context = ssl.create_default_context(cafile=trust)
    context.minimum_version = ssl.TLSVersion.TLSv1_2

    if identity:
        context.load_cert_chain(
            f"/run/tls/{identity}-chain.crt",
            f"/run/tls/{identity}.key",
        )

    return context


def request(host, context, path="/validation/service"):
    connection = http.client.HTTPSConnection(
        host,
        8080,
        context=context,
        timeout=5,
    )

    try:
        connection.connect()

        version = connection.sock.version()

        connection.request("GET", path)
        response = connection.getresponse()
        response.read(4096)

        return response.status, version

    finally:
        connection.close()


def rejected(host, context, label, certificate_error=False):
    try:
        request(host, context)

    except ssl.SSLCertVerificationError:
        if not certificate_error:
            raise

        print(f"PASS {label}")
        return

    except (ssl.SSLError, ConnectionResetError, BrokenPipeError) as exc:
        if certificate_error:
            raise

        # A transport failure is provisional until the
        # orchestration verifies server-side TLS evidence.
        print(
            f"PROVISIONAL {label}: "
            f"{type(exc).__name__}"
        )
        return

    raise AssertionError(f"FAIL {label}")


gateway_context = context_for("gateway-01")

for attempt in range(30):
    try:
        status, version = request(GMT, gateway_context)
        assert status == 200
        break
    except ConnectionRefusedError:
        time.sleep(1)
else:
    raise AssertionError("Validation endpoint not ready")


assert status == 200

print("PASS TLS-01: Trusted GMT server certificate")

rejected(
    "wrong-gmt.ca.dev.resilience.internal",
    gateway_context,
    "TLS-02: Incorrect server hostname rejected",
    certificate_error=True,
)

rejected(
    GMT,
    context_for(
        "gateway-01",
        "/run/tls/untrusted-chain.crt",
    ),
    "TLS-03: Untrusted server certificate rejected",
    certificate_error=True,
)

assert version in ("TLSv1.2", "TLSv1.3")

print(f"PASS TLS-04: Negotiated {version}")

status, _ = request(
    GATEWAY,
    context_for(),
    "/health/live",
)

assert status == 200

print("PASS TLS-05: Gateway inbound HTTPS")

assert request(GMT, gateway_context)[0] == 200

print("PASS MTLS-01: Authorized gateway certificate")

rejected(
    GMT,
    context_for(),
    "MTLS-02: Missing client certificate rejected",
)

rejected(
    GMT,
    context_for("untrusted"),
    "MTLS-03: Untrusted client certificate rejected",
)

assert request(
    GMT,
    context_for("ciam-01"),
)[0] == 403

print("PASS MTLS-04: Unauthorized CIAM identity rejected")

assert request(
    GMT,
    context_for("gmt-02"),
)[0] == 403

print("PASS MTLS-05: Unauthorized GMT identity rejected")

first = Path("/run/tls/gmt-01.crt").read_bytes()
second = Path("/run/tls/gmt-02.crt").read_bytes()

assert first != second

print("PASS MTLS-06: Independent GMT instance certificates")

assert request(GMT, gateway_context)[0] == 200

print("PASS MTLS-07: Authorized service remains available")

print("PASS: Client-side TLS boundary checks completed")
