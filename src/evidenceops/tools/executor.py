"""Dispatch validated tool calls to adapters. Graph nodes never call HIP or CTKG directly."""

from __future__ import annotations

from typing import Any

from evidenceops.domain.contracts import ClaimAssessment, EvidenceItem, TerminologyResolution
from evidenceops.persistence.repositories import Repository


class ToolExecutor:
    """Execute one already-authorised tool against the configured adapters."""

    def __init__(
        self,
        *,
        hip: Any,
        ctkg: Any,
        assessor: Any,
        repository: Repository | None = None,
    ) -> None:
        self.hip = hip
        self.ctkg = ctkg
        self.assessor = assessor
        self.repository = repository
        self.executed: list[str] = []

    def execute(self, tool_id: str, arguments: dict[str, Any], context: dict[str, Any]) -> Any:
        self.executed.append(tool_id)
        if tool_id == "search_evidence":
            items = self.hip.search(
                arguments["query"], arguments["case_id"], arguments.get("top_k", 5)
            )
            return [item.model_dump() if isinstance(item, EvidenceItem) else item for item in items]
        if tool_id == "resolve_terminology":
            result = self.ctkg.resolve(arguments["surface"], arguments.get("release_id"))
            return result.model_dump() if isinstance(result, TerminologyResolution) else result
        if tool_id == "assess_claim_support":
            evidence_ids = arguments["evidence_ids"]
            stored = context.get("evidence_by_id") or {}
            evidence = []
            for evidence_id in evidence_ids:
                payload = stored.get(evidence_id)
                if payload is None:
                    raise ValueError(f"unknown evidence id {evidence_id}")
                evidence.append(EvidenceItem.model_validate(payload))
            terminology = None
            if arguments.get("terminology"):
                terminology = TerminologyResolution.model_validate(arguments["terminology"])
            if hasattr(self.assessor, "execution_id"):
                self.assessor.execution_id = str(context.get("execution_id") or "")
            assessment = self.assessor.assess(
                claim_id=arguments["claim_id"],
                claim_text=arguments["claim_text"],
                evidence=evidence,
                terminology=terminology,
            )
            return (
                assessment.model_dump()
                if isinstance(assessment, ClaimAssessment)
                else assessment
            )
        if tool_id == "create_review_request":
            if self.repository is None:
                raise RuntimeError("review creation requires persistence")
            review = self.repository.create_review(
                task_id=arguments["task_id"],
                tenant_id=context["tenant_id"],
                reason=arguments["reason"],
                reason_code=arguments.get("reason_code") or "human_review",
                evidence_ids=arguments.get("evidence_ids") or [],
                execution_id=context.get("execution_id"),
                interrupt_payload=context.get("interrupt_payload"),
            )
            return {"review_id": review.id}
        raise ValueError(f"no executor for {tool_id}")
