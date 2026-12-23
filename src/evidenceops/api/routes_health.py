"""Liveness and readiness probes."""

from fastapi import APIRouter

from evidenceops.runtime import get_runtime

router = APIRouter()


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def ready() -> dict[str, object]:
    runtime = get_runtime()
    hip = runtime.hip.health()  # type: ignore[attr-defined]
    ctkg = runtime.ctkg.health()  # type: ignore[attr-defined]
    ready_flag = bool(hip.available and ctkg.available)
    return {
        "status": "ready" if ready_flag else "degraded",
        "integration_mode": runtime.settings.evidenceops_integration_mode,
        "hip": hip.__dict__,
        "ctkg": ctkg.__dict__,
    }
