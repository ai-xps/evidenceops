"""PostgreSQL concurrent reviewer decisions must keep one durable row."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import text

from evidenceops.application.reviews import ReviewService
from evidenceops.application.tasks import TaskService
from evidenceops.config import Settings
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime


def _postgres_url() -> str | None:
    return os.getenv("EVIDENCEOPS_TEST_POSTGRES_URL")


def _settings(url: str) -> Settings:
    return Settings(
        evidenceops_database_url=url,
        evidenceops_checkpointer="postgres",
        evidenceops_integration_mode="mock",
        evidenceops_worker_mode="offline_mock",
        evidenceops_variant="C",
    )


def _request() -> EvidenceReviewRequest:
    return EvidenceReviewRequest(
        case_id="SYN-042-REVIEW",
        claim_id="C-17",
        question="Review claim C-17 with a seeded verifier defect.",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
def test_postgres_concurrent_conflicting_decisions_keep_one_row() -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = _settings(url)
    set_runtime(build_runtime(settings))
    service = TaskService(settings)
    key = f"pg-concurrent-{uuid4()}"
    with session_scope() as session:
        repo = Repository(session)
        task = service.submit(
            repo,
            _request(),
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=key,
        )
        review = repo.latest_review_for_task(task.id)
        assert review is not None
        review_id = review.id
        task_id = task.id

    def _decide(decision: str, rationale: str) -> str:
        with session_scope() as session:
            repo = Repository(session)
            try:
                ReviewService(service).decide(
                    repo,
                    review_id=review_id,
                    tenant_id="tenant-demo",
                    reviewer_id="user-reviewer",
                    decision=decision,
                    rationale=rationale,
                )
                return "accepted"
            except ValueError as exc:
                if str(exc) == "review already decided":
                    return "conflict"
                raise

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_decide, "approve", "Concurrent Postgres synthetic approval.")
        second = pool.submit(_decide, "decline", "Concurrent Postgres synthetic decline.")
        outcomes = sorted([first.result(), second.result()])

    assert outcomes == ["accepted", "conflict"]
    with session_scope() as session:
        decisions = session.execute(
            text("SELECT count(*) FROM review_decisions WHERE review_id = :review_id"),
            {"review_id": review_id},
        ).scalar()
        task = Repository(session).get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status in {"completed", "abstained"}
    assert decisions == 1
