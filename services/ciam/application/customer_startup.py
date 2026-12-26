"""Restricted customer CIAM deployment with separate TLS listeners."""

import asyncio
import os
import signal
import ssl

import uvicorn


AUTH_ROUTES = frozenset({
    ("POST", "/auth/customer/login"),
    ("POST", "/auth/customer/refresh"),
    ("POST", "/auth/customer/logout"),
})

INTERNAL_ROUTES = frozenset({
    ("GET", "/.well-known/jwks.json"),
    ("GET", "/health/live"),
    ("GET", "/health/ready"),
})


def restrict_routes(application, allowed):
    """Enforce listener-specific routes before application dispatch."""

    async def restricted(scope, receive, send):
        if scope["type"] == "websocket":
            await send({
                "type": "websocket.close",
                "code": 1008,
            })
            return

        if scope["type"] != "http":
            return

        if (scope["method"], scope["path"]) not in allowed:
            await send({
                "type": "http.response.start",
                "status": 404,
                "headers": [
                    (b"cache-control", b"no-store"),
                    (b"content-length", b"0"),
                ],
            })

            await send({
                "type": "http.response.body",
                "body": b"",
            })
            return

        await application(scope, receive, send)

    return restricted


class CoordinatedServer(uvicorn.Server):
    """Delegate process signal handling to the shared coordinator."""

    from contextlib import contextmanager

    @contextmanager
    def capture_signals(self):
        yield


def build_server(application, port, routes, mutual_tls):
    options = {
        "app": restrict_routes(application, routes),
        "host": os.environ["CIAM_BIND_HOST"],
        "port": port,
        "lifespan": "off",
        "access_log": False,
        "proxy_headers": False,
        "ws": "none",
        "timeout_graceful_shutdown": 10,
        "ssl_keyfile": os.environ["CIAM_TLS_KEY_FILE"],
        "ssl_certfile": os.environ["CIAM_TLS_CERT_FILE"],
        "ssl_version": ssl.PROTOCOL_TLS_SERVER,
    }

    if mutual_tls:
        options.update(
            ssl_ca_certs=os.environ["CIAM_INGRESS_CLIENT_CA_FILE"],
            ssl_cert_reqs=ssl.CERT_REQUIRED,
        )

    return CoordinatedServer(uvicorn.Config(**options))


async def serve(application):
    """Run both listeners with one application lifecycle."""

    servers = [
        build_server(application, 8443, AUTH_ROUTES, True),
        build_server(application, 8080, INTERNAL_ROUTES, False),
    ]

    loop = asyncio.get_running_loop()

    def stop():
        for server in servers:
            server.should_exit = True

    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, stop)

    try:
        async with application.router.lifespan_context(application):
            tasks = [
                asyncio.create_task(server.serve())
                for server in servers
            ]

            try:
                await asyncio.wait(
                    tasks,
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                stop()

                results = await asyncio.gather(
                    *tasks,
                    return_exceptions=True,
                )

            for result in results:
                if isinstance(result, BaseException):
                    raise result

            if not all(server.started for server in servers):
                raise RuntimeError("CIAM listener startup incomplete")

    finally:
        for signum in (signal.SIGTERM, signal.SIGINT):
            loop.remove_signal_handler(signum)


def main():
    from application.main import app

    asyncio.run(serve(app))


if __name__ == "__main__":
    main()
