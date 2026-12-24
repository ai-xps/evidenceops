"""CI durability path: Postgres checkpointer with Compose/CI Postgres."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest

from evidenceops.application.tasks import TaskService
from evidenceops.config import Settings
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime


def _postgres_url() -> str | None:
    return os.getenv("EVIDENCEOPS_TEST_POSTGRES_URL")


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
def test_postgres_checkpointer_runs_c17_review_path() -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = Settings(
        evidenceops_database_url=url,
        evidenceops_checkpointer="postgres",
        evidenceops_integration_mode="mock",
        evidenceops_worker_mode="offline_mock",
        evidenceops_variant="C",
    )
    set_runtime(build_runtime(settings))
    service = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        task = service.submit(
            repo,
            EvidenceReviewRequest(
                case_id="SYN-042",
                claim_id="C-17",
                question="Review synthetic case SYN-042.",
                claim_text="Chest pain is a descendant of acute coronary syndrome.",
            ),
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=f"pg-ckpt-{uuid4()}",
        )
        response = service.build_response(repo, task)
    assert response.outcome == "contradicted"
    execution = None
    with session_scope() as session:
        repo = Repository(session)
        execution = repo.latest_execution(task.id)
    assert execution is not None
    assert execution.graph_thread_id
