"""PostgreSQL review recovery: information requests and resume failure."""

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
def test_request_more_information_survives_new_process() -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = _settings(url)
    set_runtime(build_runtime(settings))
    first = TaskService(settings)
    key = f"info-restart-{uuid4()}"
    with session_scope() as session:
        repo = Repository(session)
        task = first.submit(
            repo,
            _request(),
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=key,
        )
        review = repo.latest_review_for_task(task.id)
        assert review is not None
        ReviewService(first).decide(
            repo,
            review_id=review.id,
            tenant_id="tenant-demo",
            reviewer_id="user-reviewer",
            decision="request_more_information",
            rationale="Need the ACS overview passage locator.",
        )
        task_id = task.id
        review_id = review.id

    restarted = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status == "awaiting_information"
        review = repo.get_review(review_id, "tenant-demo")
        assert review is not None
        assert review.status == "information_requested"
        restarted.submit_owner_information(
            repo,
            task,
            "The ACS overview locator is section findings, passage ev-acs-overview.",
        )
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status in {"completed", "abstained"}
        decisions = session.execute(
            text("SELECT count(*) FROM review_decisions WHERE review_id = :review_id"),
            {"review_id": review_id},
        ).scalar()
        assert decisions == 1


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
def test_resume_failure_keeps_decision_and_pending_status(monkeypatch: pytest.MonkeyPatch) -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    settings = _settings(url)
    set_runtime(build_runtime(settings))
    service = TaskService(settings)
    key = f"resume-fail-{uuid4()}"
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

        def _boom(*_args, **_kwargs):
            raise RuntimeError("synthetic resume failure")

        monkeypatch.setattr(service, "resume_after_review", _boom)
        with pytest.raises(RuntimeError, match="synthetic resume failure"):
            ReviewService(service).decide(
                repo,
                review_id=review_id,
                tenant_id="tenant-demo",
                reviewer_id="user-reviewer",
                decision="approve",
                rationale="Decision must survive a resume crash.",
            )

    monkeypatch.undo()
    recovered = TaskService(settings)
    with session_scope() as session:
        repo = Repository(session)
        review = repo.get_review(review_id, "tenant-demo")
        assert review is not None
        assert review.resume_status == "pending"
        decisions = session.execute(
            text("SELECT count(*) FROM review_decisions WHERE review_id = :review_id"),
            {"review_id": review_id},
        ).scalar()
        assert decisions == 1
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status == "awaiting_review"
        count = recovered.reconcile_pending_resumes(repo)
        assert count >= 1
        task = repo.get_task(task_id, "tenant-demo")
        assert task is not None
        assert task.status == "completed"
        review = repo.get_review(review_id, "tenant-demo")
        assert review is not None
        assert review.resume_status == "done"
