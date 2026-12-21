import json
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer


AUTHORIZED_IDENTITY = "gateway-01.ca.dev.resilience.internal"


class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        certificate = self.connection.getpeercert()

        identities = [
            value
            for kind, value in certificate.get(
                "subjectAltName", ()
            )
            if kind == "DNS"
        ]

        authorized = identities == [AUTHORIZED_IDENTITY]

        if self.path != "/validation/service":
            status = 404
        elif authorized:
            status = 200
        else:
            status = 403

        payload = json.dumps({
            "status": status,
            "authorized": status == 200,
        }).encode()

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)


context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.minimum_version = ssl.TLSVersion.TLSv1_2
context.verify_mode = ssl.CERT_REQUIRED

context.load_cert_chain(
    "/run/tls/server-chain.crt",
    "/run/tls/server.key",
)

context.load_verify_locations(
    cafile="/run/tls/root-ca.crt"
)

# Bind only to the validation service's internal network address.
class ValidationHTTPServer(HTTPServer):

    def get_request(self):
        connection, address = self.socket.accept()

        try:
            connection.settimeout(5)

            secured = context.wrap_socket(
                connection,
                server_side=True,
            )

            return secured, address

        except ssl.SSLError as exc:
            print(
                "TLS_HANDSHAKE_REJECTED "
                f"reason={exc.reason}",
                flush=True,
            )
            connection.close()
            raise

        except OSError:
            connection.close()
            raise


server = ValidationHTTPServer(
    ("gmt-01.ca.dev.resilience.internal", 8080),
    Handler,
)

print("TLS validation endpoint ready", flush=True)

server.serve_forever()
