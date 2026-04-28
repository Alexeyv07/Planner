from __future__ import annotations

import contextvars
import json
import logging
import logging.handlers
import queue
import re
import sys
from typing import Any, Optional

from src.app.core.config import settings

request_id_var = contextvars.ContextVar("request_id", default="system")
user_id_var = contextvars.ContextVar("user_id", default="system")


class SensitiveDataFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if hasattr(record, "message"):
            record.message = self.mask_sensitive_data(record.message)
        return True

    def mask_sensitive_data(self, text: str) -> str:
        patterns = [
            (r'("password"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("token"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("api_key"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("secret"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("access_token"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("refresh_token"\s*:\s*")[^"]*(")', r'\1******\2'),
            (r'("Authorization"\s*:\s*"Bearer\s+)[^"]+(")', r'\1******\2'),
            (r'(Authorization:\s*Bearer\s+)[^\s]+', r'\1******'),
            (r'("email"\s*:\s*")[^"]*("@[^"]+")', r'\1******\2'),
            (r'(password=)[^&\s]+', r'\1******'),
            (r'(token=)[^&\s]+', r'\1******'),
            (r'(api_key=)[^&\s]+', r'\1******'),
        ]
        for pattern, replacement in patterns:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S.%fZ"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
            "user_id": user_id_var.get(),
        }

        if hasattr(record, "method"):
            log_data["method"] = record.method
        if hasattr(record, "path"):
            log_data["path"] = record.path
        if hasattr(record, "status"):
            log_data["status"] = record.status
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms

        if record.exc_info:
            log_data["error"] = record.exc_info[0].__name__
            if record.levelno >= logging.ERROR:
                log_data["stack"] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False)


_log_queue: queue.Queue = queue.Queue()
_queue_listener: Optional[logging.handlers.QueueListener] = None


def init_logging() -> None:
    global _queue_listener

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL))

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    queue_handler = logging.handlers.QueueHandler(_log_queue)
    root_logger.addHandler(queue_handler)

    handlers = []

    if settings.LOG_FORMAT == "json":
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(SensitiveDataFilter())
    handlers.append(console_handler)

    log_file_path = settings.PROJECT_DIR / settings.LOG_FILE_PATH
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_file_path),
        maxBytes=settings.LOG_ROTATE_MB * 1024 * 1024,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(SensitiveDataFilter())
    handlers.append(file_handler)

    _queue_listener = logging.handlers.QueueListener(_log_queue, *handlers)
    _queue_listener.start()


def stop_logging() -> None:
    global _queue_listener
    if _queue_listener:
        _queue_listener.stop()
        _queue_listener = None