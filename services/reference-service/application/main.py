import logging
import os
import platform
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .infrastructure.middleware import TelemetryMiddleware
from .infrastructure.telemetry import Telemetry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    app.state.telemetry = None

    if os.environ.get("OTEL_SDK_DISABLED", "true").lower() != "true":
        try:
            app.state.telemetry = Telemetry(
                "reference-service", "0.1.0"
            )
        except Exception:
            logger.warning("Telemetry initialization failed")

    try:
        yield
    finally:
        if app.state.telemetry is not None:
            try:
                app.state.telemetry.shutdown()
            except Exception:
                logger.warning("Telemetry shutdown failed")


app = FastAPI(
    title="Resilience Simulation Reference Service",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(TelemetryMiddleware)


@app.get("/")
def root():
    return {
        "service": "reference-service",
        "version": "0.1.0",
        "architecture": platform.machine(),
    }


@app.get("/health/live")
def liveness():
    return {"status": "UP"}


@app.get("/health/ready")
def readiness():
    return {"status": "READY"}
