import logging
from pathlib import Path

from monitoring import logger as logger_module
from monitoring import config as config_module


def test_log_request_and_error(tmp_path: Path, monkeypatch):
    # Logs in ein temporäres Verzeichnis umbiegen
    log_dir = tmp_path / "logs"
    log_dir.mkdir()

    monkeypatch.setattr(config_module, "REQUEST_LOG_FILE", log_dir / "requests.log")
    monkeypatch.setattr(config_module, "ERROR_LOG_FILE", log_dir / "errors.log")

    # Logger neu initialisieren
    # (Handlers leeren, damit neue Handler mit neuem Pfad benutzt werden)
    for name in ["monitoring.requests", "monitoring.errors"]:
        lg = logging.getLogger(name)
        for h in list(lg.handlers):
            lg.removeHandler(h)

    # Aufrufen
    logger_module.log_request("GET", "/test", 200, 12.34, "127.0.0.1")
    logger_module.log_error(
        "GET", "/error", "ValueError", "Something went wrong", "127.0.0.1"
    )

    request_log = config_module.REQUEST_LOG_FILE
    error_log = config_module.ERROR_LOG_FILE

    assert request_log.exists()
    assert error_log.exists()

    assert "GET /test 200" in request_log.read_text(encoding="utf-8")
    assert "ValueError" in error_log.read_text(encoding="utf-8")
