"""Structured logging configuration with sensitive data masking and trace correlation.

Provides a centralized logging setup that:
- Masks API keys and secrets in log output
- Uses structured format for observability
- Supports different levels per environment
- Optional JSON output for production log aggregation
- Trace context injection for request-to-agent correlation
"""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone

from app.core.trace import TraceContextFilter

_SENSITIVE_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(api[_-]?key|api_key|apikey)\s*[=:]\s*\S+", re.IGNORECASE), r"\1=***REDACTED***"),
    (re.compile(r"(password|secret|token)\s*[=:]\s*\S+", re.IGNORECASE), r"\1=***REDACTED***"),
    (re.compile(r"(sk-[a-zA-Z0-9]{10})[a-zA-Z0-9]+"), r"\1***"),
    (re.compile(r"(Bearer\s+)[^\s]+", re.IGNORECASE), r"\1***REDACTED***"),
    (re.compile(r"(DefaultEndpointsProtocol=)[^\s]+"), r"\1***REDACTED***"),
]


class SensitiveDataFilter(logging.Filter):
    """Log filter that masks sensitive data like API keys and passwords."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pattern, replacement in _SENSITIVE_PATTERNS:
                record.msg = pattern.sub(replacement, record.msg)
        if record.args:
            args = list(record.args) if isinstance(record.args, tuple) else [record.args]
            for i, arg in enumerate(args):
                if isinstance(arg, str):
                    for pattern, replacement in _SENSITIVE_PATTERNS:
                        args[i] = pattern.sub(replacement, args[i])
            record.args = tuple(args)
        return True


class StructuredJsonFormatter(logging.Formatter):
    """Outputs each log record as a single JSON line for log aggregation.

    Includes trace context fields (trace_id, user_id, project_id) when
    available, plus any extra fields passed via logger.info("msg", extra={...}).
    """

    _BUILTIN_ATTRS = frozenset({
        "name", "msg", "args", "created", "relativeCreated", "exc_info",
        "exc_text", "stack_info", "lineno", "funcName", "pathname",
        "filename", "module", "thread", "threadName", "process",
        "processName", "levelname", "levelno", "msecs", "message",
        "taskName",
    })

    def format(self, record: logging.LogRecord) -> str:
        record.message = record.getMessage()

        entry: dict = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.message,
        }

        for field in ("trace_id", "user_id", "project_id"):
            val = getattr(record, field, "")
            if val:
                entry[field] = val

        for key, val in record.__dict__.items():
            if key not in self._BUILTIN_ATTRS and key not in entry and not key.startswith("_"):
                entry[key] = val

        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            entry["exception"] = record.exc_text

        raw = json.dumps(entry, default=str)
        for pattern, replacement in _SENSITIVE_PATTERNS:
            raw = pattern.sub(replacement, raw)
        return raw


def configure_logging(*, debug: bool = False, structured_json: bool = False) -> None:
    """Configure application-wide logging with masking and structured format.

    Args:
        debug: Enable DEBUG level logging.
        structured_json: Use JSON formatter (for production log aggregation).
    """
    level = logging.DEBUG if debug else logging.INFO

    if structured_json:
        formatter: logging.Formatter = StructuredJsonFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    app_logger = logging.getLogger("codeintelis")
    app_logger.setLevel(level)
    app_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(SensitiveDataFilter())
    handler.addFilter(TraceContextFilter())
    app_logger.addHandler(handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
