from fastapi.testclient import TestClient

from atlasops.main import app

client = TestClient(app)


def test_liveness() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}
    assert response.headers.get("X-Request-ID")


def test_versioned_health() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "service": "atlasops-api",
        "status": "ok",
        "version": "0.1.0",
    }
