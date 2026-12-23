"""Compile the single EvidenceOps StateGraph."""

from __future__ import annotations

from typing import Any, Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from evidenceops.application.graph.nodes import (
    claim_assessor,
    evidence_researcher,
    finalise,
    human_review,
    independent_verifier,
    ingest,
    join_research,
    plan,
    revise,
    route_node,
    terminology_analyst,
    validate_plan_node,
)
from evidenceops.application.graph.state import GraphState
from evidenceops.config import Settings


def _after_validate(state: GraphState) -> str:
    if state.get("route") == "escalation" or state.get("errors"):
        return "finalise"
    return "route"


def _fanout(state: GraphState) -> Any:
    variant = state.get("variant") or "C"
    route = state.get("route") or "simple"
    request = state.get("request") or {}
    if variant in {"A", "A0"} or route == "simple":
        return "evidence_researcher"
    if variant == "B":
        return "evidence_researcher"
    if route == "complex":
        queries = list(dict.fromkeys(request.get("partition_queries") or []))[:3]
        sends: list[Send] = []
        for index, query in enumerate(queries):
            payload = dict(state)
            payload["query"] = query
            payload["subtask_id"] = f"evidence-{index+1}"
            sends.append(Send("evidence_researcher", payload))
        term_payload = dict(state)
        sends.append(Send("terminology_analyst", term_payload))
        return sends
    return ["evidence_researcher", "terminology_analyst"]


def _after_evidence(state: GraphState) -> str:
    variant = state.get("variant") or "C"
    route = state.get("route") or "simple"
    if variant == "B" and route != "simple":
        return "terminology_analyst"
    return "join_research"


def _after_join(state: GraphState) -> str:
    request = state.get("request") or {}
    variant = state.get("variant") or "C"
    if variant == "A0":
        return "finalise"
    if request.get("claim_id") or request.get("claim_text"):
        return "claim_assessor"
    return "finalise"


def _after_assessor(state: GraphState) -> str:
    if (state.get("variant") or "C") == "A0":
        return "finalise"
    return "independent_verifier"


def _after_verifier(state: GraphState) -> Literal["finalise", "revise", "human_review"]:
    disposition = (state.get("verifier") or {}).get("disposition")
    if disposition == "accept":
        return "finalise"
    if disposition == "revise" and int(state.get("revision_count") or 0) < 2:
        return "revise"
    if state.get("information_rerun_done"):
        # One bounded information re-run is allowed; do not open a second review loop.
        return "finalise"
    return "human_review"


def _after_human_review(state: GraphState) -> str:
    if state.get("information_rerun"):
        return "claim_assessor"
    return "finalise"


def build_graph(checkpointer: Any, settings: Settings | None = None):
    """Compile named nodes and conditional edges. One controller only."""

    builder = StateGraph(GraphState)
    builder.add_node("ingest", ingest)
    builder.add_node("plan", plan)
    builder.add_node("validate_plan", validate_plan_node)
    builder.add_node("route", route_node)
    builder.add_node("evidence_researcher", evidence_researcher)
    builder.add_node("terminology_analyst", terminology_analyst)
    builder.add_node("join_research", join_research)
    builder.add_node("claim_assessor", claim_assessor)
    builder.add_node("independent_verifier", independent_verifier)
    builder.add_node("revise", revise)
    builder.add_node("human_review", human_review)
    builder.add_node("finalise", finalise)

    builder.add_edge(START, "ingest")
    builder.add_edge("ingest", "plan")
    builder.add_edge("plan", "validate_plan")
    builder.add_conditional_edges(
        "validate_plan",
        _after_validate,
        {"route": "route", "finalise": "finalise"},
    )
    builder.add_conditional_edges("route", _fanout)
    builder.add_conditional_edges(
        "evidence_researcher",
        _after_evidence,
        {"terminology_analyst": "terminology_analyst", "join_research": "join_research"},
    )
    builder.add_edge("terminology_analyst", "join_research")
    builder.add_conditional_edges(
        "join_research",
        _after_join,
        {"claim_assessor": "claim_assessor", "finalise": "finalise"},
    )
    builder.add_conditional_edges(
        "claim_assessor",
        _after_assessor,
        {"independent_verifier": "independent_verifier", "finalise": "finalise"},
    )
    builder.add_conditional_edges(
        "independent_verifier",
        _after_verifier,
        {"finalise": "finalise", "revise": "revise", "human_review": "human_review"},
    )
    builder.add_edge("revise", "claim_assessor")
    builder.add_conditional_edges(
        "human_review",
        _after_human_review,
        {"claim_assessor": "claim_assessor", "finalise": "finalise"},
    )
    builder.add_edge("finalise", END)
    return builder.compile(checkpointer=checkpointer)
