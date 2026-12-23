"""Human review listing and decisions. Agent workers cannot call this path."""

from __future__ import annotations

from evidenceops.application.tasks import TaskService
from evidenceops.domain.contracts import ReviewDecision
from evidenceops.persistence.models import ReviewRequestRow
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
    ) -> ReviewDecision:
        review = repo.get_review(review_id, tenant_id)
        if review is None:
            raise KeyError("review not found")
        if review.status != "pending":
            raise ValueError("review already decided")
        row = repo.decide_review(
            review,
            reviewer_id=reviewer_id,
            decision=decision,
            rationale=rationale,
        )
        task = repo.get_task(review.task_id, tenant_id)
        if task is None:
            raise KeyError("task not found")
        self.tasks.resume_after_review(
            repo,
            task,
            {"decision": decision, "rationale": rationale, "reviewer_id": reviewer_id},
        )
        return ReviewDecision(
            review_id=review.id,
            reviewer_id=reviewer_id,
            decision=decision,  # type: ignore[arg-type]
            rationale=rationale,
            timestamp=row.timestamp.isoformat(),
        )
