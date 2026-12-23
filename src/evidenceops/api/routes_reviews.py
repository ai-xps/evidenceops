"""Reviewer-only review routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from evidenceops.api.auth import Principal
from evidenceops.api.deps import get_repo, get_review_service, require_reviewer
from evidenceops.application.reviews import ReviewService
from evidenceops.persistence.repositories import Repository

router = APIRouter(prefix="/api/v1")


class DecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str
    rationale: str = Field(min_length=1)


@router.get("/reviews")
def list_reviews(
    principal: Principal = Depends(require_reviewer),
    repo: Repository = Depends(get_repo),
    reviews: ReviewService = Depends(get_review_service),
) -> dict:
    rows = reviews.list_pending(repo, principal.tenant_id)
    return {
        "reviews": [
            {
                "review_id": row.id,
                "task_id": row.task_id,
                "reason": row.reason,
                "status": row.status,
                "requested_information": row.requested_information,
                "interrupt": (row.payload_json or {}).get("interrupt") or {},
            }
            for row in rows
        ]
    }


@router.post("/reviews/{review_id}/decision")
def decide_review(
    review_id: str,
    body: DecisionBody,
    principal: Principal = Depends(require_reviewer),
    repo: Repository = Depends(get_repo),
    reviews: ReviewService = Depends(get_review_service),
) -> dict:
    if body.decision not in {"approve", "decline", "request_more_information"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="invalid decision")
    try:
        decided = reviews.decide(
            repo,
            review_id=review_id,
            tenant_id=principal.tenant_id,
            reviewer_id=principal.sub,
            decision=body.decision,
            rationale=body.rationale,
        )
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return decided.model_dump()
