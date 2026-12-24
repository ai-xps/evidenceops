from evidenceops.application.graph.routing import build_plan, classify_route, retrieval_query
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
    evidence = next(item for item in plan.subtasks if item.role == "evidence_researcher")
    assert evidence.query == "Chest pain is a descendant of acute coronary syndrome."


def test_claim_reviews_retrieve_with_claim_text() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )
    assert retrieval_query(request) == "Chest pain is a descendant of acute coronary syndrome."


def test_simple_lookups_retrieve_with_the_question() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        question="What does the Northmere fictional ACS note say about chest pain?",
    )
    assert retrieval_query(request) == request.question


def test_fair_variant_a_keeps_assessor_and_verifier() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review claim C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )
    plan = build_plan(request, variant="A", max_concurrency=3, revision_limit=2)
    validate_plan(plan, max_concurrency=3)
    assert "claim_assessor" in plan.roles
    assert "independent_verifier" in plan.roles
    assert "terminology_analyst" not in plan.roles
    assert plan.skipped_roles.get("terminology_analyst")


def test_a0_ablation_may_skip_verifier() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review claim C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
    )
    plan = build_plan(request, variant="A0", max_concurrency=3, revision_limit=2)
    validate_plan(plan, max_concurrency=3)
    assert "independent_verifier" not in plan.roles
    assert plan.skipped_roles.get("independent_verifier")


def test_variant_a_without_verifier_is_rejected() -> None:
    plan = ExecutionPlan(
        route="standard",
        reason="unfair A",
        roles=["coordinator", "evidence_researcher", "claim_assessor"],
        subtasks=[
            PlanSubtask(id="evidence-1", role="evidence_researcher", tools=["search_evidence"]),
            PlanSubtask(id="assess-1", role="claim_assessor", depends_on=["evidence-1"], tools=["assess_claim_support"]),
        ],
        variant="A",
    )
    try:
        validate_plan(plan, max_concurrency=3)
        raise AssertionError("primary A must reserve the verifier")
    except PlanValidationError:
        pass
