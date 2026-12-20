import http.client
import json
import os
import ssl
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


CIAM = os.environ["CIAM_HOST"]
GATEWAY = os.environ["GATEWAY_HOST"]

PASSWORD = Path(
    "/run/secrets/validation-password"
).read_text().strip()

CONTEXT = ssl.create_default_context(
    cafile="/run/trust/validation.crt"
)


def request(host, path, method="GET", headers=None, body=None):
    if host == CIAM:
        connection = http.client.HTTPSConnection(
            CIAM,
            8080,
            timeout=10,
            context=CONTEXT,
        )
    elif host == GATEWAY:
        connection = http.client.HTTPConnection(
            GATEWAY,
            8080,
            timeout=10,
        )
    else:
        raise ValueError("Unapproved validation destination")

    try:
        connection.request(
            method,
            path,
            body=body,
            headers=headers or {},
        )

        response = connection.getresponse()
        payload = response.read(65537)

        assert len(payload) <= 65536

        return response.status, payload
    finally:
        connection.close()


def login(domain, username):
    status, payload = request(
        CIAM,
        f"/auth/{domain}/login",
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Origin": f"https://{domain}.test",
        },
        body=json.dumps({
            "username": username,
            "password": PASSWORD,
        }),
    )

    assert status == 200, f"Login rejected: {status}"

    return json.loads(payload)["access_token"]


def validate(domain, token):
    status, _ = request(
        GATEWAY,
        f"/validation/{domain}",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    return status


def load_tokens():
    return json.loads(
        Path("/state/tokens.json").read_text()
    )


def functional():
    customer = login("customer", "customer01")
    workforce = login("workforce", "employee01")

    assert validate("customer", customer) == 200
    print("PASS GW-01: Actual CIAM customer JWT accepted")

    assert validate("workforce", workforce) == 200
    print("PASS GW-02: Actual CIAM workforce JWT accepted")

    assert validate("workforce", customer) == 401
    print("PASS GW-03: Customer-to-workforce access rejected")

    assert validate("customer", workforce) == 401
    print("PASS GW-04: Workforce-to-customer access rejected")

    status, _ = request(
        GATEWAY,
        "/validation/customer",
    )

    assert status == 401
    print("PASS GW-05: Missing credentials rejected")

    parts = customer.split(".")
    signature = parts[2]

    replacement = "A" if signature[0] != "A" else "B"
    parts[2] = replacement + signature[1:]

    assert validate("customer", ".".join(parts)) == 401
    print("PASS GW-06: Modified JWT signature rejected")

    status, _ = request(
        GATEWAY,
        "/health/ready",
    )

    assert status == 200
    print("PASS GW-07: Gateway readiness established")

    state = Path("/state/tokens.json")

    descriptor = os.open(
        state,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    with os.fdopen(descriptor, "w") as handle:
        json.dump({
            "customer": customer,
            "workforce": workforce,
        }, handle)


def load():
    tokens = load_tokens()

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(
            lambda _: validate(
                "customer",
                tokens["customer"],
            ),
            range(200),
        ))

    assert results == [200] * 200

    print("PASS GW-08: 200 authenticated requests accepted")


def outage():
    tokens = load_tokens()

    assert validate(
        "customer", tokens["customer"]
    ) == 200

    assert validate(
        "workforce", tokens["workforce"]
    ) == 200

    print("PASS GW-09: Cached authentication during CIAM outage")


def cold_start():
    tokens = load_tokens()

    assert validate(
        "customer", tokens["customer"]
    ) == 503

    status, _ = request(
        GATEWAY,
        "/health/ready",
    )

    assert status == 503

    print("PASS GW-10: Cold gateway fails closed without CIAM")


def recovery():
    tokens = load_tokens()

    assert validate(
        "customer", tokens["customer"]
    ) == 200

    assert validate(
        "workforce", tokens["workforce"]
    ) == 200

    print("PASS GW-11: Authentication restored after CIAM recovery")


if __name__ == "__main__":
    {
        "functional": functional,
        "load": load,
        "outage": outage,
        "cold-start": cold_start,
        "recovery": recovery,
    }[sys.argv[1]]()
