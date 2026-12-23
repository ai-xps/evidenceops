from evidenceops.application.graph.routing import build_plan, classify_route
from evidenceops.application.graph.validator import validate_plan
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.domain.plan import ExecutionPlan, PlanSubtask, PlanValidationError


def test_simple_route() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        question="What does the Northmere fictional ACS note say about chest pain?",
    )
    assert classify_route(request) == "simple"


def test_cyclic_plan_rejected() -> None:
    plan = ExecutionPlan(
        route="standard",
        reason="cycle",
        roles=["coordinator", "evidence_researcher", "independent_verifier"],
        subtasks=[
            PlanSubtask(id="a", role="evidence_researcher", depends_on=["b"], tools=["search_evidence"]),
            PlanSubtask(id="b", role="terminology_analyst", depends_on=["a"], tools=["resolve_terminology"]),
        ],
    )
    try:
        validate_plan(plan, max_concurrency=3)
        raise AssertionError("expected cycle rejection")
    except PlanValidationError:
        pass


def test_standard_plan_validates() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review claim C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )
    plan = build_plan(request, variant="C", max_concurrency=3, revision_limit=2)
    validate_plan(plan, max_concurrency=3)
    assert plan.route == "standard"
