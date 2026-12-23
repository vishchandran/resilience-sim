"""Regression tests for request-level telemetry failure isolation."""

import asyncio
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from application.infrastructure.middleware import (
    TelemetryMiddleware,
)

MODULE = "application.infrastructure.middleware"


class ApplicationFailure(Exception):
    pass


class TelemetryMiddlewareTests(unittest.TestCase):

    def setUp(self):
        self.calls = 0
        self.messages = []

        self.telemetry = Mock()
        self.span = self.telemetry.tracer.start_span.return_value

        self.scope = {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "route": SimpleNamespace(path="/"),
            "app": SimpleNamespace(
                state=SimpleNamespace(
                    telemetry=self.telemetry,
                )
            ),
        }

        self.middleware = TelemetryMiddleware(
            self.application
        )

    async def application(self, scope, receive, send):
        self.calls += 1

        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [],
        })

        await send({
            "type": "http.response.body",
            "body": b"OK",
        })

    async def receive(self):
        return {
            "type": "http.request",
            "body": b"",
            "more_body": False,
        }

    async def send(self, message):
        self.messages.append(message)

    def invoke(self):
        asyncio.run(
            self.middleware(
                self.scope,
                self.receive,
                self.send,
            )
        )

    def assert_success(self):
        self.assertEqual(self.calls, 1)
        self.assertEqual(len(self.messages), 2)
        self.assertEqual(self.messages[0]["status"], 200)
        self.assertEqual(self.messages[1]["body"], b"OK")

    def test_normal_request(self):
        self.invoke()
        self.assert_success()

        self.telemetry.request_count.add.assert_called_once()
        self.telemetry.request_duration.record.assert_called_once()
        self.telemetry.logger.emit.assert_called_once()
        self.span.end.assert_called_once()

    def test_telemetry_disabled(self):
        self.scope["app"].state.telemetry = None

        self.invoke()
        self.assert_success()

        self.telemetry.tracer.start_span.assert_not_called()

    def test_context_extraction_failure(self):
        with patch.object(
            self.middleware.propagator,
            "extract",
            side_effect=RuntimeError("Injected failure"),
        ):
            self.invoke()

        self.assert_success()

    def test_span_creation_failure(self):
        self.telemetry.tracer.start_span.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

        self.telemetry.request_count.add.assert_called_once()

    def test_context_attachment_failure(self):
        with patch(
            f"{MODULE}.otel_context.attach",
            side_effect=RuntimeError("Injected failure"),
        ):
            self.invoke()

        self.assert_success()
        self.span.end.assert_called_once()

    def test_span_attribute_failure(self):
        self.span.set_attributes.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

        self.telemetry.request_count.add.assert_called_once()
        self.telemetry.logger.emit.assert_called_once()

    def test_counter_failure(self):
        self.telemetry.request_count.add.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

        self.telemetry.request_duration.record.assert_called_once()
        self.telemetry.logger.emit.assert_called_once()

    def test_histogram_failure(self):
        self.telemetry.request_duration.record.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

        self.telemetry.request_count.add.assert_called_once()
        self.telemetry.logger.emit.assert_called_once()

    def test_log_failure(self):
        self.telemetry.logger.emit.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

        self.span.end.assert_called_once()

    def test_span_completion_failure(self):
        self.span.end.side_effect = (
            RuntimeError("Injected failure")
        )

        self.invoke()
        self.assert_success()

    def test_context_cleanup_failure(self):
        with patch(
            f"{MODULE}.otel_context.detach",
            side_effect=RuntimeError("Injected failure"),
        ):
            self.invoke()

        self.assert_success()

    def test_health_endpoint_bypasses_telemetry(self):
        self.scope["path"] = "/health/live"

        self.invoke()
        self.assert_success()

        self.telemetry.tracer.start_span.assert_not_called()
        self.telemetry.request_count.add.assert_not_called()

    def test_application_exception_preserved(self):
        async def failing_application(scope, receive, send):
            self.calls += 1
            raise ApplicationFailure("Application error")

        self.middleware.app = failing_application

        with self.assertRaisesRegex(
            ApplicationFailure,
            "Application error",
        ):
            self.invoke()

        self.assertEqual(self.calls, 1)
        self.span.end.assert_called_once()

    def test_application_and_telemetry_failure(self):
        async def failing_application(scope, receive, send):
            self.calls += 1
            raise ApplicationFailure("Application error")

        self.middleware.app = failing_application

        self.span.end.side_effect = (
            RuntimeError("Injected telemetry failure")
        )

        self.telemetry.logger.emit.side_effect = (
            RuntimeError("Injected logging failure")
        )

        with self.assertRaisesRegex(
            ApplicationFailure,
            "Application error",
        ):
            self.invoke()

        self.assertEqual(self.calls, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
