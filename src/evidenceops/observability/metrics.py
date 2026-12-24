"""In-process counters. Not a substitute for a metrics backend."""

from __future__ import annotations

from collections import Counter

from evidenceops.config import Settings, get_settings

COUNTERS: Counter[str] = Counter()
REDACT_MARKERS = ("token", "secret", "password", "authorization", "api_key")


def inc(name: str, amount: int = 1) -> None:
    COUNTERS[name] += amount


def snapshot() -> dict[str, int]:
    return dict(COUNTERS)


def public_snapshot(settings: Settings | None = None) -> dict[str, object]:
    """Return counters with secrets stripped from names and never echoed as values."""

    settings = settings or get_settings()
    secrets = [
        settings.evidenceops_local_analyst_token,
        settings.evidenceops_local_reviewer_token,
        settings.evidenceops_local_other_token,
        settings.hip_api_key,
        settings.ctkg_api_key,
        settings.evidenceops_model_api_key,
    ]
    counters: dict[str, int] = {}
    for name, value in snapshot().items():
        lowered = name.lower()
        if any(marker in lowered for marker in REDACT_MARKERS):
            continue
        if any(secret and secret in name for secret in secrets):
            continue
        counters[name] = int(value)
    return {
        "counters": counters,
        "redacted": True,
        "clinical_use": False,
        "validation": "not_clinically_validated",
    }
