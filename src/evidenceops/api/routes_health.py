"""Liveness, readiness, and redacted local metrics."""

from fastapi import APIRouter

from evidenceops.observability.metrics import public_snapshot
from evidenceops.runtime import get_runtime

router = APIRouter()


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def ready() -> dict[str, object]:
    runtime = get_runtime()
    hip = runtime.hip.health()  # type: ignore[attr-defined]
    terminology_mode = runtime.settings.evidenceops_terminology_mode
    payload: dict[str, object] = {
        "integration_mode": runtime.settings.evidenceops_integration_mode,
        "terminology_mode": terminology_mode,
        "hip": hip.__dict__,
    }
    if (
        runtime.settings.evidenceops_integration_mode == "live"
        and terminology_mode == "snomed_uk"
    ):
        snowstorm = runtime.ctkg.health()  # type: ignore[attr-defined]
        payload["snowstorm"] = snowstorm.__dict__
        ready_flag = bool(hip.available and snowstorm.available)
    else:
        ctkg = runtime.ctkg.health()  # type: ignore[attr-defined]
        payload["ctkg"] = ctkg.__dict__
        ready_flag = bool(hip.available and ctkg.available)
    payload["status"] = "ready" if ready_flag else "degraded"
    return payload


@router.get("/metrics")
def metrics() -> dict[str, object]:
    return public_snapshot()
