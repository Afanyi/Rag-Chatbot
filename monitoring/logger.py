import logging
from logging.handlers import RotatingFileHandler
from typing import Optional
from .config import REQUEST_LOG_FILE, ERROR_LOG_FILE


def _create_file_logger(name: str, log_file, level=logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        # Bereits konfiguriert
        return logger

    logger.setLevel(level)

    handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,  # 1 MB
        backupCount=3,
        encoding="utf-8",
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    # Auch in der Konsole ausgeben (optional)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    return logger


def get_request_logger() -> logging.Logger:
    """Logger für eingehende Requests."""
    return _create_file_logger("monitoring.requests", REQUEST_LOG_FILE)


def get_error_logger() -> logging.Logger:
    """Logger für Fehler & Exceptions."""
    return _create_file_logger("monitoring.errors", ERROR_LOG_FILE, level=logging.ERROR)


def log_request(
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    client_ip: Optional[str] = None,
) -> None:
    logger = get_request_logger()
    msg = f"{method} {path} {status_code} | {duration_ms:.2f}ms"
    if client_ip:
        msg += f" | ip={client_ip}"
    logger.info(msg)


def log_error(
    method: str,
    path: str,
    error_type: str,
    error_message: str,
    client_ip: Optional[str] = None,
) -> None:
    logger = get_error_logger()
    msg = f"{method} {path} | {error_type}: {error_message}"
    if client_ip:
        msg += f" | ip={client_ip}"
    logger.error(msg)
