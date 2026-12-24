"""Local operational drill: health, bounded load, restore, and SLI snapshot.

This script never calls AWS and never spends money. It records local evidence only.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from evidenceops.api.app import create_app
from evidenceops.api.middleware import reset_rate_windows
from evidenceops.config import get_settings
from evidenceops.demo import run_demo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from restore_drill import _postgres_drill  # noqa: E402


def _bounded_load(client: TestClient, requests: int = 40) -> dict[str, float | int]:
    latencies: list[float] = []
    errors = 0
    for _ in range(requests):
        started = time.perf_counter()
        response = client.get("/health/live")
        latencies.append((time.perf_counter() - started) * 1000.0)
        if response.status_code != 200:
            errors += 1
    ordered = sorted(latencies)
    p95_index = min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))
    return {
        "requests": requests,
        "errors": errors,
        "p50_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[p95_index], 3),
        "max_ms": round(max(ordered), 3),
    }


def main() -> None:
    os.environ.setdefault("EVIDENCEOPS_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    os.environ.setdefault("EVIDENCEOPS_INTEGRATION_MODE", "mock")
    os.environ.setdefault("EVIDENCEOPS_CHECKPOINTER", "memory")
    get_settings.cache_clear()
    reset_rate_windows()
    app = create_app()
    with TestClient(app) as client:
        live = client.get("/health/live")
        ready = client.get("/health/ready")
        load = _bounded_load(client)
        metrics = client.get("/metrics").json()
    demo = run_demo()
    report = {
        "date": datetime.now(UTC).isoformat(),
        "clinical_use": False,
        "aws_apply": False,
        "live_status": live.status_code,
        "ready_status": ready.status_code,
        "load": load,
        "metrics": metrics,
        "mock_demo_outcome": demo.get("outcome"),
        "postgres_restore": _postgres_drill(),
        "notes": [
            "Local drill only.",
            "AWS 8.5 and production-operations 8.5 remain blocked without approved deployment.",
        ],
    }
    out = Path("var/ops-drill.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
