"""Human review listing and decisions. Agent workers cannot call this path."""

from __future__ import annotations

from datetime import UTC

from evidenceops.application.tasks import TaskService
from evidenceops.domain.contracts import ReviewDecision
from evidenceops.persistence.models import ReviewRequestRow, utcnow
from evidenceops.persistence.repositories import Repository


class ReviewService:
    def __init__(self, tasks: TaskService) -> None:
        self.tasks = tasks

    def list_pending(self, repo: Repository, tenant_id: str) -> list[ReviewRequestRow]:
        return repo.list_pending_reviews(tenant_id)

    def decide(
        self,
        repo: Repository,
        *,
        review_id: str,
        tenant_id: str,
        reviewer_id: str,
        decision: str,
        rationale: str,
        resume: bool = True,
    ) -> ReviewDecision:
        review = repo.get_review(review_id, tenant_id)
        if review is None:
            raise KeyError("review not found")
        if review.expires_at is not None:
            expires = review.expires_at
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=UTC)
            if expires < utcnow():
                raise ValueError("review expired")
        existing = repo.get_decision(review.id)
        if existing is not None:
            if existing.decision != decision or existing.reviewer_id != reviewer_id:
                raise ValueError("review already decided")
            if resume and review.resume_status == "pending":
                self._resume(repo, review, existing)
            return ReviewDecision(
                review_id=review.id,
                reviewer_id=existing.reviewer_id,
                decision=existing.decision,  # type: ignore[arg-type]
                rationale=existing.rationale,
                timestamp=existing.timestamp.isoformat(),
            )
        if review.status not in {"pending", "information_requested"}:
            raise ValueError("review already decided")
        row = repo.decide_review(
            review,
            reviewer_id=reviewer_id,
            decision=decision,
            rationale=rationale,
        )
        if resume:
            self._resume(repo, review, row)
        return ReviewDecision(
            review_id=review.id,
            reviewer_id=reviewer_id,
            decision=decision,  # type: ignore[arg-type]
            rationale=rationale,
            timestamp=row.timestamp.isoformat(),
        )

    def _resume(self, repo: Repository, review: ReviewRequestRow, row) -> None:
        task = repo.get_task(review.task_id, review.tenant_id)
        if task is None:
            raise KeyError("task not found")
        self.tasks.resume_after_review(
            repo,
            task,
            {
                "decision": row.decision,
                "rationale": row.rationale,
                "reviewer_id": row.reviewer_id,
            },
        )
        repo.mark_resume_done(review)
