from monitoring.metrics import MetricsStore
from pathlib import Path


def test_metrics_store_counts(tmp_path: Path):
    metrics_file = tmp_path / "metrics.json"
    store = MetricsStore(metrics_file)

    store.record_request("/a", 200, latency_ms=10.0)
    store.record_request("/a", 500, latency_ms=30.0)
    store.record_request("/b", 200, latency_ms=20.0)

    snapshot = store.snapshot()

    assert snapshot["total_requests"] == 3
    assert snapshot["total_errors"] == 1
    assert snapshot["per_path_requests"]["/a"] == 2
    assert snapshot["per_path_requests"]["/b"] == 1
    assert snapshot["per_path_errors"]["/a"] == 1
    assert snapshot["avg_latency_ms"] > 0
