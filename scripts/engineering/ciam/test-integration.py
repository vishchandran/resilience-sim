import json
import os
import secrets
import sys
import urllib.request
import urllib.error

from concurrent.futures import ThreadPoolExecutor
from http.cookies import SimpleCookie
from pathlib import Path
from threading import Barrier

import jwt
from jwt.algorithms import RSAAlgorithm


BASE = f"http://{os.environ['CIAM_HOST']}:8080"
PASSWORD = Path(
    "/run/secrets/validation-password"
).read_text().strip()


def request(path, payload=None, origin=None, cookie=None):
    headers = {}

    if origin:
        headers["Origin"] = origin

    if cookie:
        headers["Cookie"] = cookie

    data = None

    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers=headers,
        method="POST" if path.startswith("/auth/") else "GET",
    )

    try:
        from urllib.parse import urlsplit

        destination = urlsplit(req.full_url)

        if (
            destination.scheme != "http"
            or destination.hostname != os.environ["CIAM_HOST"]
            or destination.port != 8080
            or destination.username is not None
            or destination.password is not None
        ):
            raise ValueError("Unapproved CIAM validation destination")

        class RejectRedirects(urllib.request.HTTPRedirectHandler):
            def redirect_request(
                self, request, fp, code, msg, headers, newurl
            ):
                return None

        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            RejectRedirects()
        )

        response = opener.open(req, timeout=15)
    except urllib.error.HTTPError as error:
        response = error

    with response:
        body = response.read()
        return (
            response.status,
            response.headers,
            json.loads(body) if body else {},
        )


def check(condition, label):
    if not condition:
        raise AssertionError(label)
    print(f"PASS {label}", flush=True)


def login(domain, username, password=PASSWORD, origin=None):
    return request(
        f"/auth/{domain}/login",
        {"username": username, "password": password},
        origin or f"https://{domain}.test",
    )


def cookie_from(headers):
    parsed = SimpleCookie()
    parsed.load(headers["Set-Cookie"])
    item = next(iter(parsed.values()))
    return f"{item.key}={item.value}", item


def new_session():
    status, headers, _ = login("customer", "customer01")
    assert status == 200, f"Login status={status}"
    return cookie_from(headers)[0]


def refresh(cookie):
    return request(
        "/auth/customer/refresh",
        origin="https://customer.test",
        cookie=cookie,
    )


def functional():
    check(
        request("/health/ready")[0] == 200,
        "INT-01: Startup and readiness",
    )

    status, _, keys = request("/.well-known/jwks.json")
    assert status == 200
    key = RSAAlgorithm.from_jwk(keys["keys"][0])

    status, headers, body = login("customer", "customer01")
    assert status == 200

    claims = jwt.decode(
        body["access_token"],
        key,
        algorithms=["RS256"],
        audience="banking-api",
        issuer="resilience-sim-ciam",
    )

    check(
        claims["identity_domain"] == "customer",
        "INT-02: Customer login",
    )

    original, cookie = cookie_from(headers)

    status, _, body = login("workforce", "employee01")
    assert status == 200

    claims = jwt.decode(
        body["access_token"],
        key,
        algorithms=["RS256"],
        audience="workforce-api",
        issuer="resilience-sim-ciam",
    )

    check(
        claims["identity_domain"] == "workforce"
        and claims["roles"] == ["operator"],
        "INT-03: Workforce login",
    )

    check(
        login("workforce", "customer01")[0] == 401,
        "INT-04: Cross-domain rejection",
    )

    check(
        login("customer", "customer01",
              secrets.token_hex(16))[0] == 401,
        "INT-05: Incorrect password rejection",
    )

    check(
        login("customer", "disabled01")[0] == 401,
        "INT-06: Disabled account rejection",
    )

    check(
        bool(cookie["secure"])
        and bool(cookie["httponly"])
        and cookie["samesite"].lower() == "strict"
        and cookie["path"] == "/auth/customer",
        "INT-07: Secure cookie attributes",
    )

    check(
        login(
            "customer", "customer01",
            origin="https://untrusted.test",
        )[0] == 403,
        "INT-08: Untrusted origin rejection",
    )

    status, headers, _ = refresh(original)
    assert status == 200
    replacement, _ = cookie_from(headers)

    check(
        replacement != original,
        "INT-09: Refresh rotation",
    )

    check(
        refresh(original)[0] == 401
        and refresh(replacement)[0] == 401,
        "INT-10: Replay revokes session",
    )

    for iteration in range(5):
        original = new_session()
        barrier = Barrier(2)

        def concurrent_refresh():
            barrier.wait(timeout=5)
            return refresh(original)

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(concurrent_refresh)
                for _ in range(2)
            ]
            results = [future.result() for future in futures]

        assert sorted(
            result[0] for result in results
        ) == [200, 401], "Unexpected concurrent refresh outcomes"

        successful = next(
            result for result in results if result[0] == 200
        )

        replacement, _ = cookie_from(successful[1])

        assert refresh(replacement)[0] == 401, (
            "Replay did not revoke replacement credential"
        )

    check(
        True,
        "INT-11: Concurrent refresh protection (5 rounds)",
    )

    credential = new_session()

    status, _, _ = request(
        "/auth/customer/logout",
        origin="https://customer.test",
        cookie=credential,
    )

    check(
        status == 204 and refresh(credential)[0] == 401,
        "INT-12: Logout and refresh rejection",
    )


def prepare_restart():
    credential = new_session()
    path = Path("/state/restart-cookie")
    path.write_text(credential)
    path.chmod(0o600)


def after_restart():
    credential = Path("/state/restart-cookie").read_text()
    status, _, _ = refresh(credential)

    check(
        status == 200,
        "INT-13: Session survived application restart",
    )


def outage():
    check(
        request("/health/live")[0] == 200
        and request("/health/ready")[0] == 503
        and login("customer", "customer01")[0] == 503
        and refresh(
            "__Secure-ciam-customer-refresh=unavailable-test"
        )[0] == 503,
        "INT-14: Database outage fails closed",
    )


def load():
    def authenticate(_):
        return login("customer", "customer01")[0]

    statuses = []

    for batch in range(10):
        with ThreadPoolExecutor(max_workers=4) as executor:
            statuses.extend(
                executor.map(authenticate, range(4))
            )

    assert len(statuses) == 40
    assert 200 in statuses
    assert all(status in (200, 429) for status in statuses)

    print(
        "Load results:",
        f"requests={len(statuses)}",
        f"success={statuses.count(200)}",
        f"capacity_rejected={statuses.count(429)}",
        flush=True,
    )


actions = {
    "functional": functional,
    "prepare-restart": prepare_restart,
    "after-restart": after_restart,
    "outage": outage,
    "load": load,
}

actions[sys.argv[1]]()
