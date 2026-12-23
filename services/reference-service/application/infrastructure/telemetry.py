"""Bounded, asynchronous OpenTelemetry infrastructure."""

import logging
import os

from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor

from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
    OTLPMetricExporter,
)
from opentelemetry.exporter.otlp.proto.http.log_exporter import (
    OTLPLogExporter,
)

logger = logging.getLogger(__name__)


class Telemetry:
    """Own the telemetry provider lifecycle for one service."""

    def __init__(self, service_name, service_version):
        self._resources = []

        try:
            self._initialize(service_name, service_version)
        except Exception:
            self.shutdown()
            raise

    def _register(self, resource):
        """Register a resource immediately after construction."""
        self._resources.append(resource)
        return resource

    def _transfer(self, owner, *children):
        """Transfer cleanup responsibility to an owning resource."""
        for child in children:
            self._resources = [
                item for item in self._resources
                if item is not child
            ]

        return owner

    def _initialize(self, service_name, service_version):
        endpoint = os.environ.get(
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "http://otel-collector:4318",
        ).rstrip("/")

        resource = Resource.create({
            "service.name": service_name,
            "service.version": service_version,
            "deployment.environment.name": os.environ.get(
                "DEPLOYMENT_ENVIRONMENT", "dev"
            ),
            "cloud.region": os.environ.get(
                "SERVICE_REGION", "local"
            ),
        })

        # Trace lifecycle

        self.trace_provider = self._register(
            TracerProvider(
                resource=resource,
                shutdown_on_exit=False,
            )
        )

        trace_exporter = self._register(
            OTLPSpanExporter(
                endpoint=f"{endpoint}/v1/traces",
                timeout=2,
            )
        )

        trace_processor = self._register(
            BatchSpanProcessor(
                trace_exporter,
                max_queue_size=256,
                max_export_batch_size=64,
                schedule_delay_millis=1000,
                export_timeout_millis=2000,
            )
        )

        self._transfer(trace_processor, trace_exporter)

        self.trace_provider.add_span_processor(
            trace_processor
        )

        self._transfer(
            self.trace_provider,
            trace_processor,
        )

        # Metric lifecycle

        metric_exporter = self._register(
            OTLPMetricExporter(
                endpoint=f"{endpoint}/v1/metrics",
                timeout=2,
            )
        )

        reader = self._register(
            PeriodicExportingMetricReader(
                metric_exporter,
                export_interval_millis=10000,
                export_timeout_millis=2000,
            )
        )

        self._transfer(reader, metric_exporter)

        self.meter_provider = self._register(
            MeterProvider(
                resource=resource,
                metric_readers=[reader],
                shutdown_on_exit=False,
            )
        )

        self._transfer(self.meter_provider, reader)

        # Log lifecycle

        self.logger_provider = self._register(
            LoggerProvider(
                resource=resource,
                shutdown_on_exit=False,
            )
        )

        log_exporter = self._register(
            OTLPLogExporter(
                endpoint=f"{endpoint}/v1/logs",
                timeout=2,
            )
        )

        log_processor = self._register(
            BatchLogRecordProcessor(
                log_exporter,
                max_queue_size=256,
                max_export_batch_size=64,
                schedule_delay_millis=1000,
                export_timeout_millis=2000,
            )
        )

        self._transfer(log_processor, log_exporter)

        self.logger_provider.add_log_record_processor(
            log_processor
        )

        self._transfer(
            self.logger_provider,
            log_processor,
        )

        self.tracer = self.trace_provider.get_tracer(
            service_name
        )

        self.meter = self.meter_provider.get_meter(
            service_name
        )

        self.logger = self.logger_provider.get_logger(
            service_name
        )

        self.request_count = self.meter.create_counter(
            "http.server.request.count",
            unit="{request}",
            description="Completed HTTP requests",
        )

        self.request_duration = self.meter.create_histogram(
            "http.server.request.duration",
            unit="s",
            description="HTTP request duration",
        )

    def shutdown(self):
        """Independently release owned resources in reverse order."""

        while self._resources:
            resource = self._resources.pop()

            try:
                resource.shutdown()
            except Exception:
                try:
                    logger.warning(
                        "Telemetry shutdown failed: %s",
                        type(resource).__name__,
                    )
                except Exception:
                    pass
