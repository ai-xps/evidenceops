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


def retrieval_query(request: EvidenceReviewRequest) -> str:
    """HIP /ask is extractive. Claim text is the evidence query; the review instruction is not."""

    claim_text = (request.claim_text or "").strip()
    if claim_text:
        return claim_text[:500]
    return request.question[:500]


def retrieval_query_from_mapping(request: dict[str, object]) -> str:
    """Same retrieval rule for graph state dictionaries."""

    claim_text = str(request.get("claim_text") or "").strip()
    if claim_text:
        return claim_text[:500]
    return str(request.get("question") or "")[:500]


def build_plan(
    request: EvidenceReviewRequest,
    *,
    variant: str,
    max_concurrency: int,
    revision_limit: int,
) -> ExecutionPlan:
    route = classify_route(request)
    skipped: dict[str, str] = {}
    if variant == "A0":
        # Historical no-verifier ablation. Not the primary fair baseline.
        roles = ["coordinator", "evidence_researcher"]
        skipped = {
            "terminology_analyst": "A0 ablation skips terminology",
            "claim_assessor": "A0 ablation assesses inside finalise",
            "independent_verifier": "A0 ablation skips verifier",
        }
        subtasks = [
            PlanSubtask(
                id="evidence-1",
                role="evidence_researcher",
                query=retrieval_query(request),
                tools=["search_evidence"],
            )
        ]
        return ExecutionPlan(
            route="simple" if route == "simple" else route,  # type: ignore[arg-type]
            reason="A0 no-verifier ablation; excluded from primary ranking",
            roles=roles,  # type: ignore[arg-type]
            subtasks=subtasks,
            max_concurrency=1,
            revision_limit=revision_limit,
            variant="A0",
            skipped_roles=skipped,
        )

    if variant == "A":
        # Fair single-specialist baseline: one evidence worker, same assessor/verifier/review gates.
        skipped = {
            "terminology_analyst": "variant A uses one evidence worker and skips terminology specialist",
        }
        subtasks = [
            PlanSubtask(
                id="evidence-1",
                role="evidence_researcher",
                query=retrieval_query(request),
                tools=["search_evidence"],
            )
        ]
        roles = ["coordinator", "evidence_researcher"]
        if route != "simple":
            subtasks.extend(
                [
                    PlanSubtask(
                        id="assess-1",
                        role="claim_assessor",
                        depends_on=["evidence-1"],
                        tools=["assess_claim_support"],
                    ),
                    PlanSubtask(
                        id="verify-1",
                        role="independent_verifier",
                        depends_on=["assess-1"],
                        tools=[],
                    ),
                ]
            )
            roles.extend(["claim_assessor", "independent_verifier"])
        else:
            skipped.update(
                {
                    "claim_assessor": "no claim judgement requested",
                    "independent_verifier": "no claim draft to challenge",
                }
            )
        return ExecutionPlan(
            route=route,  # type: ignore[arg-type]
            reason="variant A fair single-agent baseline with mandatory safety gates",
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

    queries = request.partition_queries or [retrieval_query(request)]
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
