"""Regression tests for telemetry provider lifecycle isolation."""

import asyncio
import os
import threading
import time
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from application.infrastructure.telemetry import Telemetry
from application.main import lifespan

MODULE = "application.infrastructure.telemetry"


class InjectedFailure(Exception):
    pass


class TelemetryLifecycleTests(unittest.TestCase):

    def workers(self):
        return {
            thread.ident: thread.name
            for thread in threading.enumerate()
            if thread.is_alive()
        }

    def assert_no_new_workers(self, baseline):
        deadline = time.monotonic() + 3

        while True:
            remaining = {
                ident: name
                for ident, name in self.workers().items()
                if ident not in baseline
            }

            if not remaining:
                return

            if time.monotonic() >= deadline:
                self.fail(
                    f"Residual background workers: {remaining}"
                )

            time.sleep(0.05)

    def assert_initialization_failure(self, component):
        baseline = self.workers()

        with patch(
            f"{MODULE}.{component}",
            side_effect=InjectedFailure(component),
        ) as injected:

            with self.assertRaises(InjectedFailure):
                Telemetry("reference-service", "0.1.0")

            injected.assert_called_once()

        self.assert_no_new_workers(baseline)

    def test_trace_provider_failure(self):
        self.assert_initialization_failure("TracerProvider")

    def test_trace_exporter_failure(self):
        self.assert_initialization_failure("OTLPSpanExporter")

    def test_trace_processor_failure(self):
        self.assert_initialization_failure("BatchSpanProcessor")

    def test_metric_exporter_failure(self):
        self.assert_initialization_failure("OTLPMetricExporter")

    def test_metric_reader_failure(self):
        self.assert_initialization_failure(
            "PeriodicExportingMetricReader"
        )

    def test_meter_provider_failure(self):
        self.assert_initialization_failure("MeterProvider")

    def test_logger_provider_failure(self):
        self.assert_initialization_failure("LoggerProvider")

    def test_log_exporter_failure(self):
        self.assert_initialization_failure("OTLPLogExporter")

    def test_log_processor_failure(self):
        self.assert_initialization_failure(
            "BatchLogRecordProcessor"
        )

    def test_normal_lifecycle(self):
        baseline = self.workers()

        telemetry = Telemetry(
            "reference-service",
            "0.1.0",
        )

        try:
            self.assertEqual(
                len(telemetry._resources),
                3,
            )

            self.assertGreaterEqual(
                len(set(self.workers()) - set(baseline)),
                3,
            )
        finally:
            telemetry.shutdown()

        self.assertEqual(telemetry._resources, [])
        self.assert_no_new_workers(baseline)

    def test_reverse_order_shutdown(self):
        telemetry = Telemetry.__new__(Telemetry)

        trace = Mock()
        metric = Mock()
        log = Mock()

        order = []

        trace.shutdown.side_effect = (
            lambda: order.append("trace")
        )

        metric.shutdown.side_effect = (
            lambda: order.append("metric")
        )

        log.shutdown.side_effect = (
            lambda: order.append("log")
        )

        telemetry._resources = [
            trace,
            metric,
            log,
        ]

        telemetry.shutdown()

        self.assertEqual(
            order,
            ["log", "metric", "trace"],
        )

    def test_shutdown_failure_isolation(self):
        telemetry = Telemetry.__new__(Telemetry)

        trace = Mock()
        metric = Mock()
        log = Mock()

        log.shutdown.side_effect = (
            InjectedFailure("Log shutdown")
        )

        telemetry._resources = [
            trace,
            metric,
            log,
        ]

        telemetry.shutdown()

        log.shutdown.assert_called_once()
        metric.shutdown.assert_called_once()
        trace.shutdown.assert_called_once()

        self.assertEqual(telemetry._resources, [])

    def test_repeated_shutdown(self):
        telemetry = Telemetry.__new__(Telemetry)

        provider = Mock()
        telemetry._resources = [provider]

        telemetry.shutdown()
        telemetry.shutdown()

        provider.shutdown.assert_called_once()

    def test_application_startup_survives_failure(self):
        app = SimpleNamespace(
            state=SimpleNamespace()
        )

        async def run():
            async with lifespan(app):
                self.assertIsNone(app.state.telemetry)

        with patch.dict(
            os.environ,
            {"OTEL_SDK_DISABLED": "false"},
        ):
            with patch(
                "application.main.Telemetry",
                side_effect=InjectedFailure(
                    "Startup failure"
                ),
            ) as injected:

                asyncio.run(run())
                injected.assert_called_once()

    def test_application_shutdown_survives_failure(self):
        app = SimpleNamespace(
            state=SimpleNamespace()
        )

        provider = Mock()

        provider.shutdown.side_effect = (
            InjectedFailure("Shutdown failure")
        )

        async def run():
            async with lifespan(app):
                self.assertIs(
                    app.state.telemetry,
                    provider,
                )

        with patch.dict(
            os.environ,
            {"OTEL_SDK_DISABLED": "false"},
        ):
            with patch(
                "application.main.Telemetry",
                return_value=provider,
            ):
                asyncio.run(run())

        provider.shutdown.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
