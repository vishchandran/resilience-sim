"""Fail-open request telemetry with bounded attribute cardinality."""

import logging
import time

from opentelemetry import context as otel_context
from opentelemetry import trace
from opentelemetry.logs import SeverityNumber
from opentelemetry.trace import SpanKind, Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)

logger = logging.getLogger(__name__)

ALLOWED_METHODS = {
    "GET", "POST", "PUT", "PATCH", "DELETE",
    "HEAD", "OPTIONS", "CONNECT", "TRACE",
}


def _warn(stage):
    """Report telemetry degradation without disrupting requests."""
    try:
        logger.warning("Telemetry operation failed: %s", stage)
    except Exception:
        pass


def _safe(stage, operation):
    """Isolate individual telemetry operations."""
    try:
        return operation()
    except Exception:
        _warn(stage)
        return None


class TelemetryMiddleware:
    def __init__(self, app):
        self.app = app
        self.propagator = TraceContextTextMapPropagator()

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope.get("path") in (
                "/health/live",
                "/health/ready",
            )
        ):
            await self.app(scope, receive, send)
            return

        telemetry = getattr(
            scope["app"].state,
            "telemetry",
            None,
        )

        if telemetry is None:
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "OTHER")

        if method not in ALLOWED_METHODS:
            method = "OTHER"

        started = time.perf_counter()
        status_code = 500
        span = None
        token = None
        request_context = None

        async def capture_response(message):
            nonlocal status_code

            if message["type"] == "http.response.start":
                status_code = message["status"]

            await send(message)

        try:
            carrier = {
                key.decode("latin-1"): value.decode("latin-1")
                for key, value in scope.get("headers", [])
                if key.lower() in (
                    b"traceparent",
                    b"tracestate",
                )
            }

            parent_context = self.propagator.extract(carrier)

            span = telemetry.tracer.start_span(
                method,
                context=parent_context,
                kind=SpanKind.SERVER,
            )

            request_context = trace.set_span_in_context(
                span,
                parent_context,
            )

            token = otel_context.attach(request_context)

        except Exception:
            _warn("request trace initialization")

        try:
            # Application execution is deliberately outside
            # the telemetry exception handler.
            # Never retry or duplicate application execution.
            await self.app(scope, receive, capture_response)

        finally:
            try:
                route = (
                    getattr(scope.get("route"), "path", None)
                    or "unmatched"
                )

                attributes = {
                    "http.request.method": method,
                    "http.route": route,
                    "http.response.status_code": status_code,
                }

                duration = time.perf_counter() - started

                if span is not None:
                    _safe(
                        "span name",
                        lambda: span.update_name(
                            f"{method} {route}"
                        ),
                    )

                    _safe(
                        "span attributes",
                        lambda: span.set_attributes(attributes),
                    )

                    if status_code >= 500:
                        _safe(
                            "span status",
                            lambda: span.set_status(
                                Status(StatusCode.ERROR)
                            ),
                        )

                _safe(
                    "request counter",
                    lambda: telemetry.request_count.add(
                        1,
                        attributes,
                    ),
                )

                _safe(
                    "request duration",
                    lambda: telemetry.request_duration.record(
                        duration,
                        attributes,
                    ),
                )

                _safe(
                    "structured log",
                    lambda: telemetry.logger.emit(
                        timestamp=time.time_ns(),
                        severity_number=(
                            SeverityNumber.ERROR
                            if status_code >= 500
                            else SeverityNumber.INFO
                        ),
                        body="HTTP request completed",
                        severity_text=(
                            "ERROR"
                            if status_code >= 500
                            else "INFO"
                        ),
                        attributes=attributes,
                        event_name="http.request.completed",
                        context=request_context,
                    ),
                )

            except Exception:
                _warn("request telemetry finalization")

            finally:
                if span is not None:
                    _safe("span completion", span.end)

                if token is not None:
                    _safe(
                        "context cleanup",
                        lambda: otel_context.detach(token),
                    )
