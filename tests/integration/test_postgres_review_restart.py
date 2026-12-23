"""PostgreSQL checkpoint restart and resume-pending recovery."""

from __future__ import annotations

import os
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


def _settings(url: str, *, variant: str = "C") -> Settings:
    return Settings(
        evidenceops_database_url=url,
        evidenceops_checkpointer="postgres",
        evidenceops_integration_mode="mock",
        evidenceops_worker_mode="offline_mock",
        evidenceops_variant=variant,  # type: ignore[arg-type]
    )


def _request() -> EvidenceReviewRequest:
    return EvidenceReviewRequest(
        case_id="SYN-042-REVIEW",
        claim_id="C-17",
        question="Review claim C-17 with a seeded verifier defect.",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
@pytest.mark.parametrize("variant", ["A", "C"])
def test_postgres_review_survives_new_process(variant: str) -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = _settings(url, variant=variant)
    set_runtime(build_runtime(settings))
    first = TaskService(settings)
    key = f"restart-{uuid4()}"
    with session_scope() as session:
        repo = Repository(session)
        task = first.submit(
            repo,
            _request(),
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=key,
        )
        assert task.status == "awaiting_review"
        task_id = task.id
        execution = repo.latest_execution(task_id)
        assert execution is not None
        thread_id = execution.graph_thread_id
        review = repo.latest_review_for_task(task_id)
        assert review is not None
        review_id = review.id
        used = (execution.budget_json or {}).get("tool_calls_used") or 0

    restarted = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        reviews = ReviewService(restarted)
        reviews.decide(
            repo,
            review_id=review_id,
            tenant_id="tenant-demo",
            reviewer_id="user-reviewer",
            decision="approve",
            rationale="Restart-safe synthetic approval.",
        )
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status == "completed"
        execution = repo.latest_execution(task_id)
        assert execution is not None
        assert execution.graph_thread_id == thread_id
        assert ((execution.budget_json or {}).get("tool_calls_used") or 0) >= used
        reviews_for_task = session.execute(
            text("SELECT count(*) FROM review_requests WHERE task_id = :task_id"),
            {"task_id": task_id},
        ).scalar()
        assert reviews_for_task == 1


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
def test_resume_pending_recovers_after_decision_without_resume() -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = _settings(url)
    set_runtime(build_runtime(settings))
    service = TaskService(settings)
    key = f"pending-{uuid4()}"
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
        ReviewService(service).decide(
            repo,
            review_id=review.id,
            tenant_id="tenant-demo",
            reviewer_id="user-reviewer",
            decision="decline",
            rationale="Persist without resume.",
            resume=False,
        )
        assert review.resume_status == "pending"
        task_id = task.id

    recovered = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        count = recovered.reconcile_pending_resumes(repo)
        assert count >= 1
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status == "abstained"
        review = repo.latest_review_for_task(task_id)
        assert review is not None
        assert review.resume_status == "done"
        decisions = session.execute(
            text("SELECT count(*) FROM review_decisions WHERE review_id = :review_id"),
            {"review_id": review.id},
        ).scalar()
        assert decisions == 1
