"""Deterministic-first route classification."""

from __future__ import annotations

from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.domain.plan import ExecutionPlan, PlanSubtask


def classify_route(request: EvidenceReviewRequest) -> str:
    if len(request.partition_queries) >= 2:
        return "complex"
    if request.claim_id or request.claim_text:
        return "standard"
    return "simple"


def build_plan(
    request: EvidenceReviewRequest,
    *,
    variant: str,
    max_concurrency: int,
    revision_limit: int,
) -> ExecutionPlan:
    route = classify_route(request)
    skipped: dict[str, str] = {}
    if variant == "A":
        roles = ["coordinator", "evidence_researcher"]
        skipped = {
            "terminology_analyst": "variant A baseline skips terminology",
            "claim_assessor": "variant A assesses inside finalise",
            "independent_verifier": "variant A skips verifier",
        }
        subtasks = [
            PlanSubtask(
                id="evidence-1",
                role="evidence_researcher",
                query=request.question[:500],
                tools=["search_evidence"],
            )
        ]
        return ExecutionPlan(
            route="simple" if route == "simple" else route,  # type: ignore[arg-type]
            reason="variant A deterministic/single-specialist baseline",
            roles=roles,  # type: ignore[arg-type]
            subtasks=subtasks,
            max_concurrency=1,
            revision_limit=revision_limit,
            variant="A",
            skipped_roles=skipped,
        )

    if route == "simple":
        skipped = {
            "terminology_analyst": "simple lookup does not require terminology",
            "claim_assessor": "no claim judgement requested",
            "independent_verifier": "no claim draft to challenge",
        }
        return ExecutionPlan(
            route="simple",
            reason="narrow read-only question without a claim",
            roles=["coordinator", "evidence_researcher"],
            subtasks=[
                PlanSubtask(
                    id="evidence-1",
                    role="evidence_researcher",
                    query=request.question[:500],
                    tools=["search_evidence"],
                )
            ],
            max_concurrency=1,
            revision_limit=revision_limit,
            variant=variant,  # type: ignore[arg-type]
            skipped_roles=skipped,
        )

    queries = request.partition_queries or [request.question[:500]]
    # Deduplicate identical specialist queries.
    unique_queries: list[str] = []
    for item in queries:
        if item not in unique_queries:
            unique_queries.append(item)
    unique_queries = unique_queries[:max_concurrency]

    subtasks = [
        PlanSubtask(
            id=f"evidence-{index+1}",
            role="evidence_researcher",
            query=query[:500],
            tools=["search_evidence"],
        )
        for index, query in enumerate(unique_queries)
    ]
    subtasks.append(
        PlanSubtask(
            id="terminology-1",
            role="terminology_analyst",
            query=(request.claim_text or request.question)[:500],
            depends_on=[] if variant != "B" else ["evidence-1"],
            tools=["resolve_terminology"],
        )
    )
    subtasks.append(
        PlanSubtask(
            id="assess-1",
            role="claim_assessor",
            depends_on=[item.id for item in subtasks],
            tools=["assess_claim_support"],
        )
    )
    subtasks.append(
        PlanSubtask(
            id="verify-1",
            role="independent_verifier",
            depends_on=["assess-1"],
            tools=[],
        )
    )
    reason = (
        "claim assessment needs source evidence and terminology"
        if route == "standard"
        else "bounded decomposition of distinct evidence questions"
    )
    return ExecutionPlan(
        route=route,  # type: ignore[arg-type]
        reason=reason,
        roles=[
            "coordinator",
            "evidence_researcher",
            "terminology_analyst",
            "claim_assessor",
            "independent_verifier",
        ],
        subtasks=subtasks,
        max_concurrency=max_concurrency if variant != "B" else 1,
        revision_limit=revision_limit,
        variant=variant,  # type: ignore[arg-type]
        skipped_roles={},
    )
