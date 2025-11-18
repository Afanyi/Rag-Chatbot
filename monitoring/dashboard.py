from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse

from .metrics import metrics_store
from .config import ERROR_LOG_FILE

monitoring_router = APIRouter(prefix="/monitoring", tags=["monitoring"])


# ------------ API ENDPOINTS ------------ #

@monitoring_router.get("/health")
def health():
    return {"status": "ok"}


@monitoring_router.get("/stats")
def stats():
    """Gibt Metrics als JSON zurück."""
    return metrics_store.snapshot()


@monitoring_router.get("/errors")
def errors(limit: int = 50):
    """Liest die letzten Fehler."""
    if not ERROR_LOG_FILE.exists():
        return {"errors": []}

    lines = ERROR_LOG_FILE.read_text(encoding="utf-8").splitlines()
    last = lines[-limit:]
    return {"errors": last}


# ------------ HTML DASHBOARD ------------ #

@monitoring_router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page():
    """Einfaches HTML-Dashboard mit Live-Daten."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Monitoring Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 20px; background: #f5f5f5; }
            h1 { color: #2c3e50; }
            .card { background: white; padding:20px; margin-bottom:20px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.1); }
            pre { background:#eee; padding:10px; border-radius:5px; }
        </style>
        <script>
            async function refresh() {
                let stats = await fetch("/monitoring/stats").then(r => r.json());
                let errors = await fetch("/monitoring/errors").then(r => r.json());

                document.getElementById("stats").innerText = JSON.stringify(stats, null, 2);
                document.getElementById("errors").innerText = JSON.stringify(errors.errors, null, 2);
            }

            setInterval(refresh, 2000);  // alle 2 Sekunden aktualisieren
            window.onload = refresh;
        </script>
    </head>

    <body>
        <h1>📊 Monitoring Dashboard</h1>

        <div class="card">
            <h2>System Metrics</h2>
            <pre id="stats">loading...</pre>
        </div>

        <div class="card">
            <h2>Error Logs</h2>
            <pre id="errors">loading...</pre>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)
