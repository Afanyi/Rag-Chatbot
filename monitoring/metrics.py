from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from threading import Lock
from typing import Dict
from .config import METRICS_FILE


@dataclass
class Metrics:
    total_requests: int = 0
    total_errors: int = 0
    total_latency_ms: float = 0.0
    per_path_requests: Dict[str, int] = field(default_factory=dict)
    per_path_errors: Dict[str, int] = field(default_factory=dict)

    def avg_latency_ms(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.total_latency_ms / self.total_requests


class MetricsStore:
    """Thread-sichere In-Memory Metric Engine mit optionaler JSON-Persistenz."""

    def __init__(self, metrics_file: Path):
        self._metrics_file = metrics_file
        self._lock = Lock()
        self._metrics = Metrics()
        self._load_from_disk()

    # ----- intern -----

    def _load_from_disk(self) -> None:
        if self._metrics_file.exists():
            try:
                data = json.loads(self._metrics_file.read_text(encoding="utf-8"))
                self._metrics = Metrics(
                    total_requests=data.get("total_requests", 0),
                    total_errors=data.get("total_errors", 0),
                    total_latency_ms=data.get("total_latency_ms", 0.0),
                    per_path_requests=data.get("per_path_requests", {}),
                    per_path_errors=data.get("per_path_errors", {}),
                )
            except Exception:
                # Fallback: leere Metrics
                self._metrics = Metrics()

    def _save_to_disk(self) -> None:
        self._metrics_file.write_text(
            json.dumps(asdict(self._metrics), indent=2), encoding="utf-8"
        )

    # ----- API -----

    def record_request(self, path: str, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self._metrics.total_requests += 1
            self._metrics.total_latency_ms += latency_ms

            self._metrics.per_path_requests[path] = (
                self._metrics.per_path_requests.get(path, 0) + 1
            )

            if status_code >= 500:
                self._metrics.total_errors += 1
                self._metrics.per_path_errors[path] = (
                    self._metrics.per_path_errors.get(path, 0) + 1
                )

            self._save_to_disk()

    def snapshot(self) -> dict:
        with self._lock:
            data = asdict(self._metrics)
            data["avg_latency_ms"] = self._metrics.avg_latency_ms()
            return data

    def reset(self) -> None:
        with self._lock:
            self._metrics = Metrics()
            self._save_to_disk()


# Globale Instanz, die von Middleware & Dashboard genutzt wird
metrics_store = MetricsStore(METRICS_FILE)
