from fastapi import FastAPI
from monitoring import MonitoringMiddleware, monitoring_router

app = FastAPI()

# Monitoring aktivieren
app.add_middleware(MonitoringMiddleware)

# Monitoring-Router korrekt registrieren
app.include_router(monitoring_router)


@app.get("/ping")
def ping():
    return {"status": "pong"}

@app.get("/crash")
def crash():
    raise RuntimeError("Absichtlicher Fehler")
