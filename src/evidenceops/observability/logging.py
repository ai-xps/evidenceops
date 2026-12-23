"""Structured JSON logs with secret redaction."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

REDACT_KEYS = {"authorization", "token", "api_key", "password", "secret"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "component": record.name,
            "event": record.getMessage(),
        }
        extra = getattr(record, "fields", None)
        if isinstance(extra, dict):
            payload.update(_redact(extra))
        return json.dumps(payload, default=str)


def _redact(fields: dict[str, Any]) -> dict[str, Any]:
    cleaned = {}
    for key, value in fields.items():
        if key.lower() in REDACT_KEYS:
            cleaned[key] = "[redacted]"
        else:
            cleaned[key] = value
    return cleaned


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger("evidenceops")
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    root.propagate = False


def log_event(event: str, **fields: Any) -> None:
    logging.getLogger("evidenceops").info(event, extra={"fields": fields})
