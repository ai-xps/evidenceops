"""In-process SYN-042 / C-17 demo used by scripts/demo.py."""

from __future__ import annotations

import json
import os

from evidenceops.api.deps import reset_task_service
from evidenceops.application.tasks import TaskService
from evidenceops.config import get_settings
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime

C17 = EvidenceReviewRequest(
    case_id="SYN-042",
    claim_id="C-17",
    question="Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    claim_text="Chest pain is a descendant of acute coronary syndrome.",
)


def run_demo() -> dict:
    os.environ.setdefault("EVIDENCEOPS_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    get_settings.cache_clear()
    settings = get_settings()
    init_engine("sqlite+pysqlite:///:memory:")
    create_schema()
    set_runtime(build_runtime(settings))
    reset_task_service()
    service = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        task = service.submit(
            repo,
            C17,
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key="demo-c17",
        )
        payload = service.build_response(repo, task).model_dump()
        print(json.dumps({"task_id": task.id, "status": task.status, "result": payload}, indent=2))
        return payload
