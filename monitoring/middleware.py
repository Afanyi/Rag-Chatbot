import time
from typing import Callable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response, JSONResponse

from .logger import log_request, log_error
from .metrics import metrics_store


class MonitoringMiddleware(BaseHTTPMiddleware):
    """
    FastAPI-Middleware für:
    - Latenz-Messung
    - Request-Logging
    - Error-Logging
    - Metrics-Update
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:  # type: ignore[override]
        start = time.perf_counter()
        client_ip = request.client.host if request.client else None

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as exc:  # noqa: BLE001
            duration_ms = (time.perf_counter() - start) * 1000.0
            log_error(
                method=request.method,
                path=request.url.path,
                error_type=type(exc).__name__,
                error_message=str(exc),
                client_ip=client_ip,
            )
            metrics_store.record_request(
                path=request.url.path,
                status_code=500,
                latency_ms=duration_ms,
            )
            # Antwort generieren
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal Server Error (monitored)"},
            )

        duration_ms = (time.perf_counter() - start) * 1000.0

        # Logging & Metrics
        log_request(
            method=request.method,
            path=request.url.path,
            status_code=status_code,
            duration_ms=duration_ms,
            client_ip=client_ip,
        )
        metrics_store.record_request(
            path=request.url.path,
            status_code=status_code,
            latency_ms=duration_ms,
        )

        return response
