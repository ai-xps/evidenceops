from langgraph.checkpoint.memory import InMemorySaver

from evidenceops.application.graph.builder import build_graph
from evidenceops.application.graph.routing import classify_route
from evidenceops.domain.contracts import EvidenceReviewRequest


def test_graph_compiles() -> None:
    graph = build_graph(InMemorySaver())
    assert graph is not None


def test_complex_route() -> None:
    request = EvidenceReviewRequest(
        case_id="SYN-042",
        claim_id="C-17",
        question="Review claim C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
        partition_queries=["chest pain ACS descendant", "STEMI definition Northmere"],
    )
    assert classify_route(request) == "complex"
