"""Certificate-verified health check for customer CIAM."""

import http.client
import os
import socket
import ssl


class LocalHTTPSConnection(http.client.HTTPSConnection):
    """Connect locally while verifying the CIAM DNS identity."""

    def connect(self):
        raw = socket.create_connection(
            ("127.0.0.1", self.port),
            timeout=self.timeout,
        )

        try:
            self.sock = self._context.wrap_socket(
                raw,
                server_hostname=self.host,
            )
        except BaseException:
            raw.close()
            raise


def main():
    context = ssl.create_default_context(
        cafile=os.environ["CIAM_TLS_TRUST_FILE"]
    )

    context.minimum_version = ssl.TLSVersion.TLSv1_2

    connection = LocalHTTPSConnection(
        os.environ["CIAM_TLS_SERVER_NAME"],
        8080,
        timeout=2,
        context=context,
    )

    try:
        connection.request("GET", "/health/live")
        response = connection.getresponse()

        if response.status != 200:
            raise RuntimeError("CIAM health check failed")

        response.read()

    finally:
        connection.close()


if __name__ == "__main__":
    main()
