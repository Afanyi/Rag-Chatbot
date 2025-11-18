from fastapi import FastAPI
from fastapi.testclient import TestClient

from monitoring import monitoring_router
from monitoring.metrics import metrics_store


def create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(monitoring_router)
    return app


def test_health_endpoint():
    app = create_app()
    client = TestClient(app)

    resp = client.get("/monitoring/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_stats_endpoint():
    metrics_store.reset()
    # künstlich etwas incrementieren
    metrics_store.record_request("/foo", 200, 10.0)

    app = create_app()
    client = TestClient(app)

    resp = client.get("/monitoring/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_requests"] == 1
    assert data["per_path_requests"]["/foo"] == 1
