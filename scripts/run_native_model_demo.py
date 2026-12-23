"""Opt-in genuine native-model synthetic run. Not used by default CI."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from evidenceops.api.deps import reset_task_service
from evidenceops.application.tasks import TaskService
from evidenceops.config import Settings, get_settings
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime


def main() -> int:
    provider = os.environ.get("EVIDENCEOPS_MODEL_PROVIDER", "")
    model = os.environ.get("EVIDENCEOPS_MODEL_NAME", "")
    if not provider or not model:
        print("Set EVIDENCEOPS_MODEL_PROVIDER and EVIDENCEOPS_MODEL_NAME for a genuine run.")
        return 2
    os.environ["EVIDENCEOPS_WORKER_MODE"] = "native_model"
    os.environ.setdefault("EVIDENCEOPS_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    os.environ.setdefault("EVIDENCEOPS_INTEGRATION_MODE", "mock")
    os.environ.setdefault("EVIDENCEOPS_CHECKPOINTER", "memory")
    get_settings.cache_clear()
    reset_task_service()
    settings = Settings()
    init_engine(settings.evidenceops_database_url)
    create_schema()
    set_runtime(build_runtime(settings))
    service = TaskService(settings)
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )
    with session_scope() as session:
        repo = Repository(session)
        task = service.submit(
            repo,
            request,
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=f"native-{datetime.now(UTC).timestamp()}",
        )
        execution = repo.latest_execution(task.id)
        calls = repo.list_model_calls(execution.id) if execution else []
        report = {
            "scoreboard": "evidenceops_model",
            "date": datetime.now(UTC).isoformat(),
            "task_id": task.id,
            "status": task.status,
            "outcome": (task.response_json or {}).get("outcome"),
            "worker_mode": settings.evidenceops_worker_mode,
            "provider": provider,
            "model": model,
            "model_calls": [
                {
                    "role": call.role,
                    "provider": call.provider,
                    "model": call.model,
                    "status": call.status,
                    "latency_ms": call.latency_ms,
                    "input_tokens": call.input_tokens,
                    "output_tokens": call.output_tokens,
                    "request_id": call.request_id,
                }
                for call in calls
            ],
            "limitations": [
                "Synthetic teaching case. Not clinically validated.",
                "A fake provider run is not genuine model evidence.",
            ],
        }
    out = Path("evals/reports/native_model_demo.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not calls:
        return 1
    if any(call["provider"] in {"", "fake"} for call in report["model_calls"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
