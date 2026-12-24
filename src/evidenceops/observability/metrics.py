"""In-process counters and latency SLIs. Not a substitute for a metrics backend."""

from __future__ import annotations

from collections import Counter

from evidenceops.config import Settings, get_settings

COUNTERS: Counter[str] = Counter()
LATENCIES_MS: list[float] = []
REDACT_MARKERS = ("token", "secret", "password", "authorization", "api_key")
_LATENCY_CAP = 2048


def inc(name: str, amount: int = 1) -> None:
    COUNTERS[name] += amount


def observe_latency(elapsed_ms: float) -> None:
    """Keep a bounded in-process sample of request latency in milliseconds."""

    LATENCIES_MS.append(elapsed_ms)
    if len(LATENCIES_MS) > _LATENCY_CAP:
        del LATENCIES_MS[: len(LATENCIES_MS) - _LATENCY_CAP]


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[index], 3)


def snapshot() -> dict[str, int]:
    return dict(COUNTERS)


def latency_sli() -> dict[str, float | int | None]:
    samples = list(LATENCIES_MS)
    return {
        "samples": len(samples),
        "p50_ms": _percentile(samples, 50),
        "p95_ms": _percentile(samples, 95),
        "max_ms": round(max(samples), 3) if samples else None,
    }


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
        "latency_ms": latency_sli(),
        "redacted": True,
        "clinical_use": False,
        "validation": "not_clinically_validated",
        "sli_source": "in_process_local",
    }
