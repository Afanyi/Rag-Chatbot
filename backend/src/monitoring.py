import json
import logging
import time
from collections import defaultdict
from pathlib import Path
from typing import Callable, Dict, Any, List

from fastapi import Request
from fastapi.responses import HTMLResponse
from starlette.middleware.base import BaseHTTPMiddleware

from config import Config


# === Logging-Setup ===
log_dir = Path(Config.LOG_DIR)
log_dir.mkdir(parents=True, exist_ok=True)

request_log_path = Path(Config.REQUEST_LOG_FILE)
error_log_path = Path(Config.ERROR_LOG_FILE)

request_logger = logging.getLogger("monitoring.requests")
request_logger.setLevel(logging.INFO)

if not request_logger.handlers:
    rh = logging.FileHandler(request_log_path, encoding="utf-8")
    rh.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
    request_logger.addHandler(rh)

error_logger = logging.getLogger("monitoring.errors")
error_logger.setLevel(logging.ERROR)

if not error_logger.handlers:
    eh = logging.FileHandler(error_log_path, encoding="utf-8")
    eh.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    error_logger.addHandler(eh)


# === Metriken im Speicher ===
_metrics = {
    "total_requests": 0,
    "total_errors": 0,
    "total_latency_ms": 0.0,
    "per_path_requests": defaultdict(int),
    "per_path_errors": defaultdict(int),
}


class MonitoringMiddleware(BaseHTTPMiddleware):
    """
    FastAPI Middleware:
    - zählt alle Requests
    - misst Latenz
    - loggt Fehler in eigenes Logfile
    """

    async def dispatch(self, request: Request, call_next: Callable):
        start = time.perf_counter()
        path = request.url.path
        _metrics["total_requests"] += 1
        _metrics["per_path_requests"][path] += 1

        status_code = 200
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as exc:  # noqa: BLE001
            status_code = 500
            _metrics["total_errors"] += 1
            _metrics["per_path_errors"][path] += 1

            error_logger.exception(
                f"{request.method} {path} | ERROR: {exc} | "
                f"client={request.client.host if request.client else 'unknown'}"
            )
            # Fehler weiterwerfen, damit FastAPI einen 500er erzeugt
            raise
        finally:
            latency_ms = (time.perf_counter() - start) * 1000.0
            _metrics["total_latency_ms"] += latency_ms
            request_logger.info(
                f"{request.method} {path} | status={status_code} | "
                f"latency_ms={latency_ms:.3f}"
            )


def get_metrics() -> Dict[str, Any]:
    """
    Stellt Metriken als Python-Dict bereit.
    """
    total_req = _metrics["total_requests"] or 1  # division by zero vermeiden
    avg_latency = _metrics["total_latency_ms"] / total_req

    return {
        "total_requests": _metrics["total_requests"],
        "total_errors": _metrics["total_errors"],
        "total_latency_ms": _metrics["total_latency_ms"],
        "avg_latency_ms": avg_latency,
        "per_path_requests": dict(_metrics["per_path_requests"]),
        "per_path_errors": dict(_metrics["per_path_errors"]),
    }


def get_error_logs(limit: int = 50) -> List[str]:
    """
    Gibt die letzten 'limit' Zeilen aus dem Error-Log zurück.
    """
    if not error_log_path.exists():
        return []

    lines = error_log_path.read_text(encoding="utf-8").splitlines()
    return lines[-limit:]


def render_dashboard_html() -> HTMLResponse:
    """
    Erzeugt ein sehr einfaches HTML-Dashboard, ähnlich deiner Folie.
    """
    metrics = get_metrics()
    error_lines = get_error_logs()

    metrics_json = json.dumps(metrics, indent=4, ensure_ascii=False)
    errors_json = json.dumps(error_lines, indent=2, ensure_ascii=False)

    html = f"""
    <!DOCTYPE html>
    <html lang="de">
    <head>
        <meta charset="utf-8">
        <title>Monitoring Dashboard</title>
        <style>
            body {{
                font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                margin: 2rem;
                background-color: #f5f5f5;
            }}
            h1 {{
                margin-bottom: 0.5rem;
            }}
            h2 {{
                margin-top: 2rem;
            }}
            .card {{
                background: white;
                border-radius: 8px;
                padding: 1rem;
                margin-bottom: 1rem;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            }}
            pre {{
                white-space: pre-wrap;
                word-wrap: break-word;
            }}
        </style>
    </head>
    <body>
        <h1>Monitoring Dashboard</h1>

        <div class="card">
            <h2>System Metrics</h2>
            <pre>{metrics_json}</pre>
        </div>

        <div class="card">
            <h2>Error Logs</h2>
            <pre>{errors_json}</pre>
        </div>
    </body>
    </html>
    """

    return HTMLResponse(content=html)
