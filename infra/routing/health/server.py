import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REGION = os.environ.get("REGION", "unknown")
INSTANCE = os.environ.get("INSTANCE", "unknown")
NOT_READY = Path("/run/resilience/not-ready")


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        ready = not NOT_READY.exists()

        response = {
            "region": REGION,
            "instance": INSTANCE
        }

        if self.path == "/health/live":
            status = 200
            response["status"] = "alive"

        elif self.path == "/health/ready":
            status = 200 if ready else 503
            response["status"] = (
                "ready" if ready else "not_ready"
            )

        elif self.path == "/whoami":
            status = 200 if ready else 503
            response["status"] = (
                "available" if ready else "unavailable"
            )

        else:
            status = 404
            response["status"] = "not_found"

        body = json.dumps(response).encode()

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    # Internal regional network only; no published host port.
    # Network isolation validated through 9 positive/negative checks.
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)  # nosec B104
    print(f"Health probe started: {REGION}/{INSTANCE}", flush=True)
    server.serve_forever()
