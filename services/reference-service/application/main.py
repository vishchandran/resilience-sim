import platform

from fastapi import FastAPI

app = FastAPI(
    title="Resilience Simulation Reference Service",
    version="0.1.0",
)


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
