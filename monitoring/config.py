from pathlib import Path

# Basis-Verzeichnis (einfach: aktuelles Arbeitsverzeichnis)
BASE_DIR = Path(__file__).resolve().parent.parent

# Logs
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

REQUEST_LOG_FILE = LOG_DIR / "requests.log"
ERROR_LOG_FILE = LOG_DIR / "errors.log"

# Metrics
METRICS_DIR = BASE_DIR / "metrics"
METRICS_DIR.mkdir(parents=True, exist_ok=True)

METRICS_FILE = METRICS_DIR / "metrics.json"
