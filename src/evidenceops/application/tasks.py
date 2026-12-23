"""Task submission, graph execution, and response assembly."""

from __future__ import annotations

from typing import Any

from langgraph.types import Command

from evidenceops.application.graph.budgets import Budget
from evidenceops.application.graph.builder import build_graph
from evidenceops.application.graph.context import bind_invocation, reset_invocation
from evidenceops.config import Settings, get_settings
from evidenceops.domain.contracts import (
    ClaimAssessment,
    EvidenceItem,
    EvidenceOpsResponse,
    EvidenceReviewRequest,
    ExecutionPlanSummary,
    TerminologyResolution,
)
from evidenceops.observability.logging import log_event
from evidenceops.observability.metrics import inc
from evidenceops.observability.tracing import span
from evidenceops.persistence.checkpoints import build_checkpointer
from evidenceops.persistence.models import TaskRow
from evidenceops.persistence.repositories import Repository
from evidenceops.runtime import gateway_for, get_runtime, set_runtime


class ConflictError(ValueError):
    """Raised when an idempotency key is reused with a different body."""


class TaskService:
    """Authenticated task lifecycle around one compiled LangGraph controller."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        set_runtime(get_runtime())
        self.checkpointer = build_checkpointer(self.settings)
        self.graph = build_graph(self.checkpointer, self.settings)

    def submit(
        self,
        repo: Repository,
        request: EvidenceReviewRequest,
        *,
        tenant_id: str,
        owner_id: str,
        idempotency_key: str,
        variant: str | None = None,
        force_verifier_defect: bool = False,
    ) -> TaskRow:
        existing = repo.get_task_by_idempotency(tenant_id, idempotency_key)
        payload = request.model_dump()
        if existing is not None:
            if existing.request_json != payload:
                raise ConflictError("idempotency key reused with a different body")
            return existing

        variant = variant or self.settings.evidenceops_variant
        task = repo.create_task(
            tenant_id=tenant_id,
            owner_id=owner_id,
            idempotency_key=idempotency_key,
            case_id=request.case_id,
            claim_id=request.claim_id,
            request_json=payload,
        )
        repo.transition(task, "queued", task.id)
        repo.transition(task, "running", task.id)
        execution = repo.create_execution(task.id, variant)
        repo.save_runtime(
            execution,
            worker_mode=self.settings.evidenceops_worker_mode,
            runtime={"worker_mode": self.settings.evidenceops_worker_mode},
        )
        self._run(
            repo,
            task,
            execution.id,
            payload,
            variant=variant,
            force_verifier_defect=force_verifier_defect
            or request.case_id == "SYN-042-REVIEW",
        )
        return task

    def resume_after_review(
        self,
        repo: Repository,
        task: TaskRow,
        decision: dict[str, Any],
    ) -> TaskRow:
        execution = repo.latest_execution(task.id)
        if execution is None:
            raise RuntimeError("missing execution")
        runtime = get_runtime()
        gateway = gateway_for(repo, runtime)
        gateway.cache_enabled = execution.variant == "D"
        budget = Budget.from_dict(
            execution.budget_json,
            wall_clock_seconds=self.settings.evidenceops_wall_clock_seconds,
            max_tool_calls=self.settings.evidenceops_max_tool_calls,
            revision_limit=self.settings.evidenceops_revision_limit,
            max_concurrency=self.settings.evidenceops_max_concurrency,
        )
        tokens = bind_invocation(repo=repo, gateway=gateway, budget=budget)
        try:
            result = self.graph.invoke(
                Command(resume=decision),
                {"configurable": {"thread_id": execution.graph_thread_id}},
            )
            repo.save_budget(execution, budget.persist_dict())
        finally:
            reset_invocation(tokens)
        self._finalise_task(repo, task, execution, result)
        return task

    def submit_owner_information(
        self,
        repo: Repository,
        task: TaskRow,
        information: str,
    ) -> TaskRow:
        if task.status != "awaiting_information":
            raise ValueError("task is not awaiting owner information")
        review = repo.latest_review_for_task(task.id)
        if review is None:
            raise KeyError("review not found")
        repo.save_owner_information(review, information)
        return self.resume_after_review(
            repo,
            task,
            {"decision": "information_supplied", "information": information},
        )

    def reconcile_pending_resumes(self, repo: Repository) -> int:
        recovered = 0
        for review in repo.list_resume_pending():
            task = repo.get_task(review.task_id, review.tenant_id)
            decision_row = repo.get_decision(review.id)
            if task is None or decision_row is None:
                continue
            if decision_row.decision == "request_more_information" and not review.owner_information:
                payload = {
                    "decision": "request_more_information",
                    "rationale": decision_row.rationale,
                    "reviewer_id": decision_row.reviewer_id,
                }
            elif review.owner_information:
                payload = {
                    "decision": "information_supplied",
                    "information": review.owner_information,
                }
            else:
                payload = {
                    "decision": decision_row.decision,
                    "rationale": decision_row.rationale,
                    "reviewer_id": decision_row.reviewer_id,
                }
            self.resume_after_review(repo, task, payload)
            repo.mark_resume_done(review)
            recovered += 1
        return recovered

    def _run(
        self,
        repo: Repository,
        task: TaskRow,
        execution_id: str,
        payload: dict[str, Any],
        *,
        variant: str,
        force_verifier_defect: bool,
    ) -> None:
        runtime = get_runtime()
        gateway = gateway_for(repo, runtime)
        gateway.cache_enabled = variant == "D"
        budget = Budget(
            wall_clock_seconds=self.settings.evidenceops_wall_clock_seconds,
            max_tool_calls=self.settings.evidenceops_max_tool_calls,
            revision_limit=self.settings.evidenceops_revision_limit,
            max_concurrency=self.settings.evidenceops_max_concurrency,
        )
        initial = {
            "task_id": task.id,
            "execution_id": execution_id,
            "tenant_id": task.tenant_id,
            "owner_id": task.owner_id,
            "request": payload,
            "variant": variant,
            "force_verifier_defect": force_verifier_defect,
            "inject": payload.get("claim_id") == "C-20",
            "revision_count": 0,
            "evidence_ids": [],
            "terminology_ids": [],
            "errors": [],
            "roles_invoked": [],
        }
        tokens = bind_invocation(repo=repo, gateway=gateway, budget=budget)
        try:
            with span("graph.invoke", task_id=task.id, execution_id=execution_id):
                result = self.graph.invoke(
                    initial,
                    {"configurable": {"thread_id": execution_id}},
                )
            execution_row = repo.latest_execution(task.id)
            if execution_row is not None:
                repo.save_budget(execution_row, budget.persist_dict())
        except Exception:
            repo.transition(task, "failed", execution_id)
            inc("tasks_failed")
            raise
        finally:
            reset_invocation(tokens)
        execution = repo.latest_execution(task.id)
        assert execution is not None
        self._finalise_task(repo, task, execution, result)

    def _finalise_task(
        self,
        repo: Repository,
        task: TaskRow,
        execution: Any,
        result: dict[str, Any],
    ) -> None:
        if result.get("__interrupt__"):
            review = repo.latest_review_for_task(task.id)
            waiting_for_information = bool(review and review.status == "information_requested")
            nxt = "awaiting_information" if waiting_for_information else "awaiting_review"
            if task.status == "running":
                repo.transition(task, nxt, execution.id)
            elif task.status == "awaiting_review" and nxt == "awaiting_information":
                repo.transition(task, "awaiting_information", execution.id)
            repo.pause_execution(
                execution,
                route=str(result.get("route") or ""),
                outcome="human_review_required",
            )
            task.response_json = self.build_response(repo, task, result).model_dump()
            inc("tasks_awaiting_review")
            log_event("task_interrupted", task_id=task.id, status=task.status)
            return
        outcome = str(result.get("outcome") or "abstained")
        if outcome == "abstained":
            nxt = "abstained"
        elif outcome == "human_review_required":
            nxt = "awaiting_review"
        else:
            nxt = "completed"
        if task.status in {"awaiting_review", "awaiting_information"}:
            repo.transition(task, "completed" if nxt == "completed" else "abstained", execution.id)
        elif task.status == "running":
            repo.transition(task, nxt, execution.id)
        repo.finish_execution(execution, route=str(result.get("route") or ""), outcome=outcome)
        task.response_json = self.build_response(repo, task, result).model_dump()
        inc("tasks_finished")
        log_event("task_finished", task_id=task.id, outcome=outcome)

    def build_response(
        self,
        repo: Repository,
        task: TaskRow,
        result: dict[str, Any] | None = None,
    ) -> EvidenceOpsResponse:
        stored = task.response_json if result is None else None
        if stored and result is None:
            return EvidenceOpsResponse.model_validate(stored)
        result = result or {}
        citations = [
            EvidenceItem.model_validate(row.payload_json) for row in repo.list_evidence(task.id)
        ]
        assessment_row = repo.latest_assessment(task.id)
        assessment = (
            ClaimAssessment.model_validate(assessment_row.payload_json)
            if assessment_row
            else None
        )
        terminology_row = repo.latest_terminology(task.id)
        terminology = (
            TerminologyResolution.model_validate(terminology_row.payload_json)
            if terminology_row
            else None
        )
        plan = result.get("plan") or {}
        invoked = list(dict.fromkeys(result.get("roles_invoked") or plan.get("roles") or []))
        skipped = result.get("skipped_roles") or plan.get("skipped_roles") or {}
        variant = str(result.get("variant") or plan.get("variant") or "C")
        parallel = []
        if variant in {"C", "D"} and (result.get("route") or plan.get("route")) in {
            "standard",
            "complex",
        }:
            parallel = [["evidence_researcher", "terminology_analyst"]]
        outcome = result.get("outcome") or (stored or {}).get("outcome") or "abstained"
        if task.status in {"awaiting_review", "awaiting_information"}:
            outcome = "human_review_required"
        limitations = [
            "Synthetic teaching system. Not clinically validated. Not for patient care.",
            "HIP generated answers are ignored; citations only.",
        ]
        if terminology and terminology.outcome == "abstained":
            limitations.append(f"terminology abstained: {terminology.abstain_reason}")
        latest = repo.latest_execution(task.id)
        return EvidenceOpsResponse(
            task_id=task.id,
            trace_id=latest.id if latest is not None else task.id,
            outcome=outcome,  # type: ignore[arg-type]
            citations=citations,
            assessment=assessment,
            terminology=terminology,
            execution_plan=ExecutionPlanSummary(
                route=str(result.get("route") or plan.get("route") or "simple"),
                reason=str(plan.get("reason") or ""),
                roles_invoked=invoked,
                roles_skipped=skipped,
                parallel_groups=parallel,
                budget_configured={
                    "wall_clock_seconds": self.settings.evidenceops_wall_clock_seconds,
                    "max_tool_calls": self.settings.evidenceops_max_tool_calls,
                    "revision_limit": self.settings.evidenceops_revision_limit,
                    "max_concurrency": self.settings.evidenceops_max_concurrency,
                },
                budget_used={
                    key: value
                    for key, value in (result.get("budget") or {"tool_calls_used": 0}).items()
                    if isinstance(value, int)
                },
                verifier_disposition=(result.get("verifier") or {}).get("disposition"),
                revision_count=int(result.get("revision_count") or 0),
                escalation=None,
                model_runtime_ids=self._runtime_ids(repo, task),
                evidence_refs=[item.evidence_id for item in citations],
                variant=variant,
            ),
            limitations=limitations,
        )

    def _runtime_ids(self, repo: Repository, task: TaskRow) -> list[str]:
        latest = repo.latest_execution(task.id)
        if latest is None:
            return [self.settings.evidenceops_worker_mode]
        calls = repo.list_model_calls(latest.id)
        if calls:
            ids = []
            for call in calls:
                label = f"{call.worker_mode}:{call.provider}:{call.model}".strip(":")
                if label not in ids:
                    ids.append(label)
            return ids
        return [latest.worker_mode or self.settings.evidenceops_worker_mode]
