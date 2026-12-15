import platform

from fastapi.testclient import TestClient
from application.main import app

client = TestClient(app)


def test_service_identity():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "service": "reference-service",
        "version": "0.1.0",
        "architecture": platform.machine(),
    }


def test_liveness():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "UP"}


def test_readiness():
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "READY"}


def test_unknown_endpoint():
    response = client.get("/unknown")
    assert response.status_code == 404


def test_unsupported_method():
    response = client.post("/health/live")
    assert response.status_code == 405
