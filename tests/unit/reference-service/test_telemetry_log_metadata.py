"""Regression tests for structured log event metadata."""

import asyncio
import time
import unittest

from types import SimpleNamespace
from unittest.mock import Mock

from opentelemetry.logs import SeverityNumber

from application.infrastructure.middleware import (
    TelemetryMiddleware,
)


class TelemetryLogMetadataTests(unittest.TestCase):

    def execute_request(self, status):
        telemetry = Mock()
        messages = []

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "route": SimpleNamespace(path="/"),
            "app": SimpleNamespace(
                state=SimpleNamespace(
                    telemetry=telemetry,
                )
            ),
        }

        async def application(scope, receive, send):
            await send({
                "type": "http.response.start",
                "status": status,
                "headers": [],
            })

            await send({
                "type": "http.response.body",
                "body": b"response",
            })

        async def receive():
            return {
                "type": "http.request",
                "body": b"",
                "more_body": False,
            }

        async def send(message):
            messages.append(message)

        middleware = TelemetryMiddleware(application)

        before = time.time_ns()

        asyncio.run(
            middleware(scope, receive, send)
        )

        after = time.time_ns()

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["status"], status)

        telemetry.logger.emit.assert_called_once()

        metadata = telemetry.logger.emit.call_args.kwargs

        return metadata, before, after

    def test_event_timestamp(self):
        metadata, before, after = self.execute_request(200)

        timestamp = metadata["timestamp"]

        self.assertIsInstance(timestamp, int)
        self.assertGreaterEqual(timestamp, before)
        self.assertLessEqual(timestamp, after)

    def test_success_severity(self):
        metadata, _, _ = self.execute_request(200)

        self.assertEqual(
            metadata["severity_number"],
            SeverityNumber.INFO,
        )

        self.assertEqual(
            metadata["severity_text"],
            "INFO",
        )

    def test_client_error_severity(self):
        metadata, _, _ = self.execute_request(404)

        self.assertEqual(
            metadata["severity_number"],
            SeverityNumber.INFO,
        )

        self.assertEqual(
            metadata["severity_text"],
            "INFO",
        )

    def test_server_error_severity(self):
        metadata, _, _ = self.execute_request(500)

        self.assertEqual(
            metadata["severity_number"],
            SeverityNumber.ERROR,
        )

        self.assertEqual(
            metadata["severity_text"],
            "ERROR",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
