"""Health endpoint tests — no database, no network."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"


def test_health_deep_shape() -> None:
    response = client.get("/api/v1/health/deep")
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert set(body) == {"status", "database", "ai", "storage"}
    for key in ("database", "ai", "storage"):
        assert isinstance(body[key]["ok"], bool)


def test_openapi_exposes_health() -> None:
    response = client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


def test_cors_preflight_allows_frontend() -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
