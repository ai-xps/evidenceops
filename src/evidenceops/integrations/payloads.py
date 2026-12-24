"""Fail-closed helpers for untrusted HIP and CTKG HTTP payloads."""

from __future__ import annotations

from typing import Any

from evidenceops.integrations.base import AdapterError


def require_object(body: Any, source: str) -> dict[str, Any]:
    """Reject a non-object payload. Upstream JSON is untrusted data."""

    if not isinstance(body, dict):
        raise AdapterError("malformed", f"{source} response must be a JSON object")
    return body


def require_nonempty_str(payload: dict[str, Any], key: str, source: str) -> str:
    """Require a present, non-blank string field. Missing provenance fails closed."""

    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AdapterError("malformed", f"{source} missing {key}")
    return value


def optional_str(payload: dict[str, Any], key: str, source: str) -> str:
    """Accept a missing optional string as empty, but reject a non-string value."""

    if key not in payload or payload.get(key) is None:
        return ""
    value = payload.get(key)
    if not isinstance(value, str):
        raise AdapterError("malformed", f"{source} field {key} must be a string")
    return value
