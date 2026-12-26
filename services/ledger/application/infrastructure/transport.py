import http.client
import json
import ssl
from urllib.parse import urlsplit


MAX_RESPONSE_BYTES = 65536
JWKS_PATH = "/.well-known/jwks.json"


class JWKSFetcher:
    def __init__(self, origin, ca_file=None):
        parsed = urlsplit(origin)

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Trusted HTTPS CIAM origin required")

        self._host = parsed.hostname
        self._port = parsed.port or 443

        self._context = ssl.create_default_context(
            cafile=ca_file
        )

        self._context.minimum_version = ssl.TLSVersion.TLSv1_2

    def __call__(self):
        connection = http.client.HTTPSConnection(
            self._host,
            self._port,
            timeout=2,
            context=self._context,
        )

        try:
            connection.request(
                "GET",
                JWKS_PATH,
                headers={
                    "Accept": "application/json",
                    "Connection": "close",
                },
            )

            response = connection.getresponse()

            if response.status != 200:
                raise ValueError("JWKS request rejected")

            content_type = response.getheader(
                "Content-Type", ""
            ).split(";")[0].strip().lower()

            if content_type != "application/json":
                raise ValueError("Invalid JWKS content type")

            payload = response.read(MAX_RESPONSE_BYTES + 1)

            if len(payload) > MAX_RESPONSE_BYTES:
                raise ValueError("JWKS response too large")

            return json.loads(payload)

        finally:
            connection.close()
