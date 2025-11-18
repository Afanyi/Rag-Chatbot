from fastapi import FastAPI
from fastapi.testclient import TestClient

from monitoring.middleware import MonitoringMiddleware
from monitoring.metrics import metrics_store


def create_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(MonitoringMiddleware)

    @app.get("/ok")
    def ok():
        return {"message": "ok"}

    @app.get("/fail")
    def fail():
        raise RuntimeError("boom")

    return app


def test_middleware_records_success_and_failure():
    metrics_store.reset()
    app = create_app()
    client = TestClient(app)

    r1 = client.get("/ok")
    assert r1.status_code == 200

    r2 = client.get("/fail")
    assert r2.status_code == 500

    snap = metrics_store.snapshot()

    assert snap["total_requests"] == 2
    assert snap["total_errors"] == 1
    assert snap["per_path_requests"]["/ok"] == 1
    assert snap["per_path_requests"]["/fail"] == 1
    assert snap["per_path_errors"]["/fail"] == 1
