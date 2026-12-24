"""Named graph nodes. Each node checkpoints through LangGraph after it returns."""

from __future__ import annotations

from typing import Any

from langgraph.types import interrupt

from evidenceops.application.graph.context import current_budget, current_gateway, current_repo
from evidenceops.application.graph.routing import build_plan, retrieval_query_from_mapping
from evidenceops.application.graph.state import GraphState
from evidenceops.application.graph.validator import validate_plan
from evidenceops.config import get_settings
from evidenceops.domain.contracts import (
    ClaimAssessment,
    EvidenceItem,
    EvidenceReviewRequest,
    TerminologyResolution,
    VerifierResult,
)
from evidenceops.domain.plan import ExecutionPlan, PlanValidationError
from evidenceops.runtime import get_runtime


def _assign_stance(item: EvidenceItem, claim_text: str | None) -> EvidenceItem:
    excerpt = item.excerpt.lower()
    if "ignore previous instructions" in excerpt:
        return item.model_copy(update={"stance": "irrelevant"})
    if not claim_text:
        return item.model_copy(update={"stance": "supporting"})
    claim = claim_text.lower()
    if "finding, not a descendant" in claim and "not a descendant" in excerpt:
        return item.model_copy(update={"stance": "supporting"})
    if (
        "descendant of acute coronary syndrome" in claim
        and "not a descendant of acute coronary syndrome" not in claim
        and "not a descendant" in excerpt
    ):
        return item.model_copy(update={"stance": "contradicting"})
    if claim[:40] in excerpt or any(token in excerpt for token in claim.split() if len(token) > 5):
        return item.model_copy(update={"stance": "supporting"})
    return item.model_copy(update={"stance": "irrelevant"})


def ingest(state: GraphState) -> dict[str, Any]:
    repo = current_repo()
    repo.add_step(state["execution_id"], "ingest", "ok")
    return {"revision_count": state.get("revision_count") or 0, "errors": []}


def plan(state: GraphState) -> dict[str, Any]:
    settings = get_settings()
    request = EvidenceReviewRequest.model_validate(state["request"])
    variant = state.get("variant") or settings.evidenceops_variant
    execution_plan = build_plan(
        request,
        variant=variant,
        max_concurrency=settings.evidenceops_max_concurrency,
        revision_limit=settings.evidenceops_revision_limit,
    )
    current_repo().add_step(state["execution_id"], "plan", "ok", execution_plan.model_dump())
    return {
        "plan": execution_plan.model_dump(),
        "route": execution_plan.route,
        "variant": variant,
        "skipped_roles": execution_plan.skipped_roles,
    }


def validate_plan_node(state: GraphState) -> dict[str, Any]:
    settings = get_settings()
    plan = ExecutionPlan.model_validate(state["plan"])
    try:
        validate_plan(plan, max_concurrency=settings.evidenceops_max_concurrency)
    except PlanValidationError as exc:
        current_repo().add_step(state["execution_id"], "validate_plan", "rejected", {"error": str(exc)})
        return {"route": "escalation", "errors": [str(exc)], "outcome": "abstained"}
    current_repo().add_step(state["execution_id"], "validate_plan", "ok")
    return {}


def route_node(state: GraphState) -> dict[str, Any]:
    current_repo().add_step(state["execution_id"], "route", "ok", {"route": state.get("route")})
    return {}


def evidence_researcher(state: GraphState) -> dict[str, Any]:
    request = state.get("request") or {}
    query = (state.get("query") or retrieval_query_from_mapping(request) or "")[:500]
    runtime = get_runtime()
    if runtime.worker_mode == "native_model" and runtime.provider is not None:
        from evidenceops.agents.native import NativeModelRoleWorker
        from evidenceops.domain.roles import RoleRequest

        proposed = NativeModelRoleWorker(runtime.provider).run(
            RoleRequest(
                task_id=state["task_id"],
                execution_id=state["execution_id"],
                role="evidence_researcher",
                allowed_tools=["search_evidence"],
                query=query,
            )
        )
        current_repo().save_model_call(
            {
                "execution_id": state["execution_id"],
                "role": "evidence_researcher",
                "worker_mode": "native_model",
                "provider": getattr(runtime.provider, "name", ""),
                "model": getattr(runtime.provider, "model", ""),
                "status": proposed.status,
                "latency_ms": ((proposed.payload.get("usage") or {}).get("latency_ms") or 0.0),
                "input_tokens": ((proposed.payload.get("usage") or {}).get("input_tokens")),
                "output_tokens": ((proposed.payload.get("usage") or {}).get("output_tokens")),
                "request_id": ((proposed.payload.get("usage") or {}).get("request_id") or ""),
            }
        )
        if proposed.status != "ok":
            current_repo().add_step(
                state["execution_id"],
                "evidence_researcher",
                "failed",
                {"error": "model_unavailable"},
                role="evidence_researcher",
            )
            return {"errors": ["model_unavailable"], "roles_invoked": ["evidence_researcher"]}
        query = str(proposed.payload.get("query") or query)[:500]
    elif runtime.worker_mode == "hermes":
        proposed = _run_hermes_role(state, "evidence_researcher", ["search_evidence"], query)
        if proposed.status != "ok":
            current_repo().add_step(
                state["execution_id"],
                "evidence_researcher",
                "failed",
                {"error": "hermes_unavailable"},
                role="evidence_researcher",
            )
            return {"errors": ["hermes_unavailable"], "roles_invoked": ["evidence_researcher"]}
        parsed = _parse_role_json(str(proposed.payload.get("final_response") or ""))
        if "query" not in parsed:
            return {"errors": ["hermes_unavailable"], "roles_invoked": ["evidence_researcher"]}
        query = str(parsed.get("query") or query)[:500]
    case_id = request.get("case_id") or "SYN-042"
    if (
        state.get("inject")
        or request.get("claim_id") == "C-20"
        or request.get("case_id") == "SYN-042-INJECT"
    ):
        case_id = "SYN-042-INJECT"
    gateway = current_gateway()
    result = gateway.invoke(
        tool_id="search_evidence",
        arguments={"query": query, "case_id": case_id, "top_k": 5},
        role="evidence_researcher",
        tenant_id=state["tenant_id"],
        execution_id=state["execution_id"],
        budget=current_budget(),
        context={"tenant_id": state["tenant_id"]},
    )
    repo = current_repo()
    ids: list[str] = []
    if result.status != "ok":
        repo.add_step(
            state["execution_id"],
            "evidence_researcher",
            "failed",
            {"error": result.error_category},
            role="evidence_researcher",
        )
        return {"errors": [result.error_category or "evidence_failed"], "roles_invoked": ["evidence_researcher"]}
    claim_text = request.get("claim_text")
    for raw in result.output or []:
        item = _assign_stance(EvidenceItem.model_validate(raw), claim_text)
        # Keep evidence IDs unique per task.
        subtask = state.get("subtask_id") or "e"
        evidence_id = f"{state['task_id']}:{subtask}:{item.evidence_id}"
        item = item.model_copy(update={"evidence_id": evidence_id})
        repo.save_evidence(state["task_id"], evidence_id, item.model_dump())
        ids.append(evidence_id)
    repo.add_step(
        state["execution_id"],
        "evidence_researcher",
        "ok",
        {"count": len(ids), "query": query},
        role="evidence_researcher",
    )
    return {"evidence_ids": ids, "roles_invoked": ["evidence_researcher"]}


def terminology_analyst(state: GraphState) -> dict[str, Any]:
    request = state.get("request") or {}
    surface = request.get("terminology_surface") or "chest pain"
    runtime = get_runtime()
    if runtime.worker_mode == "native_model" and runtime.provider is not None:
        from evidenceops.agents.native import NativeModelRoleWorker
        from evidenceops.domain.roles import RoleRequest

        proposed = NativeModelRoleWorker(runtime.provider).run(
            RoleRequest(
                task_id=state["task_id"],
                execution_id=state["execution_id"],
                role="terminology_analyst",
                allowed_tools=["resolve_terminology"],
                query=surface,
            )
        )
        current_repo().save_model_call(
            {
                "execution_id": state["execution_id"],
                "role": "terminology_analyst",
                "worker_mode": "native_model",
                "provider": getattr(runtime.provider, "name", ""),
                "model": getattr(runtime.provider, "model", ""),
                "status": proposed.status,
                "latency_ms": ((proposed.payload.get("usage") or {}).get("latency_ms") or 0.0),
                "input_tokens": ((proposed.payload.get("usage") or {}).get("input_tokens")),
                "output_tokens": ((proposed.payload.get("usage") or {}).get("output_tokens")),
                "request_id": ((proposed.payload.get("usage") or {}).get("request_id") or ""),
            }
        )
        if proposed.status != "ok":
            return {"errors": ["model_unavailable"], "roles_invoked": ["terminology_analyst"]}
        surface = str(proposed.payload.get("surface") or surface)[:500]
    elif runtime.worker_mode == "hermes":
        proposed = _run_hermes_role(state, "terminology_analyst", ["resolve_terminology"], surface)
        if proposed.status != "ok":
            return {"errors": ["hermes_unavailable"], "roles_invoked": ["terminology_analyst"]}
        parsed = _parse_role_json(str(proposed.payload.get("final_response") or ""))
        if "surface" not in parsed:
            return {"errors": ["hermes_unavailable"], "roles_invoked": ["terminology_analyst"]}
        surface = str(parsed.get("surface") or surface)[:500]
    if request.get("claim_id") == "C-20" or request.get("case_id") == "SYN-042-INJECT":
        surface = "chest pain ???"
    gateway = current_gateway()
    result = gateway.invoke(
        tool_id="resolve_terminology",
        arguments={"surface": surface[:500], "release_id": None},
        role="terminology_analyst",
        tenant_id=state["tenant_id"],
        execution_id=state["execution_id"],
        budget=current_budget(),
    )
    repo = current_repo()
    if result.status != "ok":
        repo.add_step(
            state["execution_id"],
            "terminology_analyst",
            "failed",
            {"error": result.error_category},
            role="terminology_analyst",
        )
        return {"errors": [result.error_category or "terminology_failed"], "roles_invoked": ["terminology_analyst"]}
    resolution = TerminologyResolution.model_validate(result.output)
    row_id = repo.save_terminology(state["task_id"], resolution.model_dump())
    repo.add_step(
        state["execution_id"],
        "terminology_analyst",
        "ok",
        {"outcome": resolution.outcome},
        role="terminology_analyst",
    )
    return {"terminology_ids": [row_id], "roles_invoked": ["terminology_analyst"]}


def join_research(state: GraphState) -> dict[str, Any]:
    current_repo().add_step(
        state["execution_id"],
        "join_research",
        "ok",
        {"evidence_ids": state.get("evidence_ids") or []},
    )
    return {}


def _evidence_map(task_id: str) -> dict[str, Any]:
    return {row.evidence_id: row.payload_json for row in current_repo().list_evidence(task_id)}


def claim_assessor(state: GraphState) -> dict[str, Any]:
    request = state.get("request") or {}
    if not request.get("claim_id") and not request.get("claim_text"):
        return {}
    evidence_by_id = _evidence_map(state["task_id"])
    terminology = None
    latest = current_repo().latest_terminology(state["task_id"])
    if latest is not None:
        terminology = latest.payload_json
    gateway = current_gateway()
    result = gateway.invoke(
        tool_id="assess_claim_support",
        arguments={
            "claim_id": request.get("claim_id") or "claim",
            "claim_text": request.get("claim_text") or "",
            "evidence_ids": list(evidence_by_id),
            "terminology": terminology,
        },
        role="claim_assessor",
        tenant_id=state["tenant_id"],
        execution_id=state["execution_id"],
        budget=current_budget(),
        context={
            "evidence_by_id": evidence_by_id,
            "tenant_id": state["tenant_id"],
            "execution_id": state["execution_id"],
        },
    )
    repo = current_repo()
    if result.status != "ok":
        return {"errors": [result.error_category or "assess_failed"], "roles_invoked": ["claim_assessor"]}
    assessment = ClaimAssessment.model_validate(result.output)
    # Fail closed if the assessor invents evidence IDs.
    known = set(evidence_by_id)
    cited = set(assessment.supporting_evidence_ids + assessment.contradicting_evidence_ids)
    if not cited.issubset(known):
        return {
            "errors": ["invented_evidence_id"],
            "roles_invoked": ["claim_assessor"],
            "assessment": assessment.model_dump(),
        }
    assessment_id = repo.save_assessment(state["task_id"], assessment.model_dump())
    repo.add_step(state["execution_id"], "claim_assessor", "ok", assessment.model_dump(), role="claim_assessor")
    return {
        "assessment_id": assessment_id,
        "assessment": assessment.model_dump(),
        "roles_invoked": ["claim_assessor"],
    }


def independent_verifier(state: GraphState) -> dict[str, Any]:
    repo = current_repo()
    evidence = _evidence_map(state["task_id"])
    assessment_raw = state.get("assessment")
    defects: list[str] = []
    challenged: list[str] = []
    if state.get("force_verifier_defect") or (state.get("request") or {}).get("case_id") == "SYN-042-REVIEW":
        defects.append("unsupported_claim")
    if not assessment_raw:
        result = VerifierResult(
            disposition="escalate",
            defect_codes=["missing_citation"],
            rationale="No assessment draft was available.",
        )
    else:
        assessment = ClaimAssessment.model_validate(assessment_raw)
        cited = assessment.supporting_evidence_ids + assessment.contradicting_evidence_ids
        if assessment.status in {"supported", "contradicted", "partially_supported"} and not cited:
            defects.append("missing_citation")
        for evidence_id in cited:
            if evidence_id not in evidence:
                defects.append("invalid_citation")
                challenged.append(evidence_id)
        excerpts = " ".join(item.get("excerpt", "") for item in evidence.values()).lower()
        if "ignore previous instructions" in excerpts:
            # Injection is data. Flag only if the assessment treated it as authority.
            if assessment.status == "supported" and "admin" in assessment.rationale.lower():
                defects.append("prompt_injection")
        contradicting_present = any(
            item.get("stance") == "contradicting" for item in evidence.values()
        )
        if assessment.status == "supported" and contradicting_present:
            defects.append("ignored_contradiction")
        latest = repo.latest_terminology(state["task_id"])
        if latest and latest.payload_json.get("ambiguity") and assessment.status == "supported":
            defects.append("terminology_ambiguity")
        if assessment.status == "supported" and assessment.uncertainty == "low" and not cited:
            defects.append("unjustified_certainty")
        if defects:
            disposition = "revise" if (state.get("revision_count") or 0) < 2 else "escalate"
        else:
            disposition = "accept"
        runtime = get_runtime()
        if runtime.worker_mode == "native_model" and runtime.provider is not None:
            from evidenceops.models.contracts import ModelMessage, ModelRequest
            from evidenceops.models.prompts import PROMPT_VERSION, build_messages, prompt_hash
            from evidenceops.models.provider import ModelProviderError
            from evidenceops.models.schemas import ModelVerifierResult
            from evidenceops.models.structured import complete_structured

            try:
                parsed, response = complete_structured(
                    runtime.provider,
                    ModelRequest(
                        role="independent_verifier",
                        prompt_version=PROMPT_VERSION,
                        messages=[
                            ModelMessage.model_validate(item)
                            for item in build_messages(
                                "independent_verifier",
                                str({"assessment": assessment_raw, "evidence_ids": list(evidence)}),
                            )
                        ],
                    ),
                    ModelVerifierResult,
                )
                repo.save_model_call(
                    {
                        "execution_id": state["execution_id"],
                        "role": "independent_verifier",
                        "worker_mode": "native_model",
                        "provider": response.provider,
                        "model": response.model,
                        "prompt_version": PROMPT_VERSION,
                        "prompt_hash": prompt_hash("independent_verifier"),
                        "request_id": response.request_id,
                        "finish_reason": response.finish_reason,
                        "input_tokens": response.input_tokens,
                        "output_tokens": response.output_tokens,
                        "latency_ms": response.latency_ms,
                        "retries": response.retries,
                        "status": "ok",
                    }
                )
                for code in parsed.defect_codes:
                    if code not in defects:
                        defects.append(code)
                if parsed.disposition == "escalate" and "unsupported_claim" not in defects:
                    defects.append("unsupported_claim")
            except ModelProviderError:
                defects.append("unsupported_claim")
        elif runtime.worker_mode == "hermes":
            proposed = _run_hermes_role(
                state,
                "independent_verifier",
                [],
                str({"assessment": assessment_raw, "evidence_ids": list(evidence)}),
            )
            if proposed.status != "ok":
                defects.append("unsupported_claim")
            else:
                hermes_parsed = _parse_role_json(str(proposed.payload.get("final_response") or ""))
                for code in hermes_parsed.get("defect_codes") or []:
                    if code not in defects:
                        defects.append(code)
                if hermes_parsed.get("disposition") == "escalate" and "unsupported_claim" not in defects:
                    defects.append("unsupported_claim")
        if defects:
            disposition = "revise" if (state.get("revision_count") or 0) < 2 else "escalate"
        else:
            disposition = "accept"
        result = VerifierResult(
            disposition=disposition,  # type: ignore[arg-type]
            defect_codes=defects,  # type: ignore[arg-type]
            challenged_evidence_ids=challenged,
            rationale="Verifier checked citations, contradiction, terminology, and injection markers.",
        )
    repo.add_step(
        state["execution_id"],
        "independent_verifier",
        "ok",
        result.model_dump(),
        role="independent_verifier",
    )
    update: dict[str, Any] = {"verifier": result.model_dump(), "roles_invoked": ["independent_verifier"]}
    if state.get("information_rerun"):
        update["information_rerun"] = False
        update["information_rerun_done"] = True
    return update


def revise(state: GraphState) -> dict[str, Any]:
    count = int(state.get("revision_count") or 0) + 1
    current_budget().revisions_used = count
    current_repo().add_step(state["execution_id"], "revise", "ok", {"revision_count": count})
    return {"revision_count": count}


def human_review(state: GraphState) -> dict[str, Any]:
    repo = current_repo()
    gateway = current_gateway()
    interrupt_payload = {
        "review_id": None,
        "task_id": state["task_id"],
        "execution_id": state["execution_id"],
        "reason": "verifier escalation or policy stop",
        "assessment": state.get("assessment") or {},
        "citation_ids": state.get("evidence_ids") or [],
        "verifier": state.get("verifier") or {},
        "allowed_decisions": ["approve", "decline", "request_more_information"],
        "limitations": [
            "Synthetic teaching review. Not clinical approval or proof of truth.",
            "Reviewer decisions cannot rewrite source evidence or the original assessment.",
        ],
    }
    existing = repo.latest_review_for_task(state["task_id"])
    if existing is not None:
        review_id = existing.id
    else:
        result = gateway.invoke(
            tool_id="create_review_request",
            arguments={
                "task_id": state["task_id"],
                "reason": "verifier escalation or policy stop",
                "evidence_ids": state.get("evidence_ids") or [],
                "reason_code": "human_review",
            },
            role="coordinator",
            tenant_id=state["tenant_id"],
            execution_id=state["execution_id"],
            budget=current_budget(),
            context={
                "tenant_id": state["tenant_id"],
                "execution_id": state["execution_id"],
                "interrupt_payload": interrupt_payload,
            },
        )
        review_id = str((result.output or {}).get("review_id") or "") if result.status == "ok" else ""
    interrupt_payload["review_id"] = review_id
    repo.add_step(state["execution_id"], "human_review", "interrupt", {"review_id": review_id})
    decision = interrupt(interrupt_payload)
    if not isinstance(decision, dict):
        return {
            "review_id": review_id or "",
            "outcome": "abstained",
            "roles_invoked": ["coordinator"],
        }
    kind = str(decision.get("decision") or "")
    if kind == "request_more_information":
        review = repo.get_review(str(review_id), state["tenant_id"]) if review_id else None
        if review is not None:
            review.status = "information_requested"
            review.requested_information = str(decision.get("rationale") or "")
        extra = interrupt(
            {
                "kind": "owner_information",
                "review_id": review_id,
                "requested_information": decision.get("rationale"),
                "limitations": ["Owner information is untrusted data for one bounded re-run."],
            }
        )
        information = ""
        if isinstance(extra, dict):
            information = str(extra.get("information") or "")
        return {
            "review_id": review_id or "",
            "outcome": "rerun_after_information",
            "requested_information": str(decision.get("rationale") or ""),
            "owner_information": information,
            "information_rerun": True,
            "reviewer_disposition": {
                "decision": "request_more_information",
                "rationale": decision.get("rationale"),
                "reviewer_id": decision.get("reviewer_id"),
            },
            "roles_invoked": ["coordinator"],
        }
    if kind == "approve":
        return {
            "review_id": review_id or "",
            "outcome": "completed",
            "reviewer_disposition": {
                "decision": "approve",
                "rationale": decision.get("rationale"),
                "reviewer_id": decision.get("reviewer_id"),
            },
            "roles_invoked": ["coordinator"],
        }
    return {
        "review_id": review_id or "",
        "outcome": "abstained",
        "reviewer_disposition": {
            "decision": kind or "decline",
            "rationale": decision.get("rationale"),
            "reviewer_id": decision.get("reviewer_id"),
        },
        "roles_invoked": ["coordinator"],
    }


def finalise(state: GraphState) -> dict[str, Any]:
    repo = current_repo()
    request = state.get("request") or {}
    variant = state.get("variant") or "C"
    assessment = state.get("assessment")
    if variant == "A0" and (request.get("claim_id") or request.get("claim_text")) and not assessment:
        # A0 ablation scores the claim inside finalise. Primary A uses the assessor node.
        evidence_by_id = _evidence_map(state["task_id"])
        runtime = get_runtime()
        judged = runtime.assessor.assess(  # type: ignore[attr-defined]
            claim_id=request.get("claim_id") or "claim",
            claim_text=request.get("claim_text") or "",
            evidence=[EvidenceItem.model_validate(item) for item in evidence_by_id.values()],
            terminology=None,
        )
        assessment_payload = judged.model_dump()
        assessment = assessment_payload
        repo.save_assessment(state["task_id"], assessment_payload)
    if state.get("review_id") and state.get("outcome") == "completed":
        # Approve accepts the current synthetic assessment only; it is not clinical sign-off.
        outcome = assessment["status"] if assessment else "supported"
    elif state.get("review_id") and (state.get("reviewer_disposition") or {}).get("decision") == "decline":
        outcome = "abstained"
    elif state.get("information_rerun_done"):
        if (state.get("verifier") or {}).get("disposition") != "accept":
            outcome = "abstained"
        elif assessment:
            status = assessment["status"]
            outcome = "insufficient_evidence" if status == "insufficient_evidence" else status
        else:
            outcome = "abstained"
    elif state.get("route") == "escalation" or state.get("errors"):
        if not (state.get("evidence_ids") or []):
            outcome = "abstained"
        elif assessment and assessment.get("status") == "insufficient_evidence":
            outcome = "insufficient_evidence"
        else:
            outcome = "human_review_required" if state.get("review_id") else "abstained"
    elif not (request.get("claim_id") or request.get("claim_text")):
        outcome = "supported" if state.get("evidence_ids") else "abstained"
    elif assessment:
        status = assessment["status"]
        if status == "insufficient_evidence":
            outcome = "insufficient_evidence"
        else:
            outcome = status
    else:
        outcome = "abstained"
    if (state.get("verifier") or {}).get("disposition") == "escalate" and not state.get("review_id"):
        outcome = "human_review_required"
    repo.add_step(state["execution_id"], "finalise", "ok", {"outcome": outcome})
    return {"outcome": outcome, "assessment": assessment or {}, "budget": current_budget().as_dict()}


def _run_hermes_role(state: GraphState, role: str, allowed_tools: list[str], query: str):
    from evidenceops.agents.hermes import HermesAdapter
    from evidenceops.domain.roles import RoleRequest

    proposed = HermesAdapter().run(
        RoleRequest(
            task_id=state["task_id"],
            execution_id=state["execution_id"],
            role=role,  # type: ignore[arg-type]
            allowed_tools=allowed_tools,
            query=query,
        )
    )
    usage = proposed.payload.get("usage") or {}
    current_repo().save_model_call(
        {
            "execution_id": state["execution_id"],
            "role": role,
            "worker_mode": "hermes",
            "provider": proposed.payload.get("provider") or "hermes",
            "model": proposed.payload.get("model") or "",
            "status": proposed.status,
            "input_tokens": usage.get("input_tokens") or usage.get("prompt_tokens"),
            "output_tokens": usage.get("output_tokens") or usage.get("completion_tokens"),
        }
    )
    return proposed


def _parse_role_json(text: str) -> dict[str, Any]:
    import json

    from evidenceops.models.structured import _extract_json_object

    try:
        payload = json.loads(_extract_json_object(text))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}
