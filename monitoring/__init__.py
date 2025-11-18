"""
Monitoring & Observability Paket.

Bietet:
- MonitoringMiddleware: FastAPI-Middleware für Logging & Metrics
- monitoring_router: REST-Dashboard unter /monitoring
"""

from .middleware import MonitoringMiddleware
from .dashboard import monitoring_router

__all__ = ["MonitoringMiddleware", "monitoring_router"]
