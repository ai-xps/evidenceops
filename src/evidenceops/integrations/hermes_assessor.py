"""Hermes-backed claim assessor. Fail closed; never substitute mock or native workers."""

from __future__ import annotations

import json

from evidenceops.agents.hermes import HermesAdapter
from evidenceops.domain.contracts import ClaimAssessment, EvidenceItem, TerminologyResolution
from evidenceops.domain.roles import RoleRequest
from evidenceops.models.provider import ModelProviderError
from evidenceops.models.schemas import ModelClaimAssessment
from evidenceops.models.structured import parse_model_json
from evidenceops.persistence.repositories import Repository


class HermesClaimAssessor:
    implementation = "hermes"

    def __init__(self, *, repository: Repository | None = None, execution_id: str = "") -> None:
        self.repository = repository
        self.execution_id = execution_id
        self.adapter = HermesAdapter()

    def assess(
        self,
        *,
        claim_id: str,
        claim_text: str,
        evidence: list[EvidenceItem],
        terminology: TerminologyResolution | None,
    ) -> ClaimAssessment:
        known = {item.evidence_id for item in evidence}
        payload = {
            "claim_id": claim_id,
            "claim_text": claim_text,
            "evidence": [
                {
                    "evidence_id": item.evidence_id,
                    "source_id": item.source_id,
                    "source_version": item.source_version,
                    "excerpt": item.excerpt,
                    "stance": item.stance,
                }
                for item in evidence
            ],
            "terminology": terminology.model_dump() if terminology else None,
        }
        result = self.adapter.run(
            RoleRequest(
                task_id="hermes-assess",
                execution_id=self.execution_id or "hermes-assess",
                role="claim_assessor",
                allowed_tools=[],
                evidence_refs=list(known),
                query=json.dumps(payload),
            )
        )
        if result.status != "ok":
            self._record(result, status="failed")
            raise ModelProviderError("hermes_blocked", result.limitations[0] if result.limitations else "Hermes assessor failed")
        try:
            parsed = parse_model_json(str(result.payload.get("final_response") or ""), ModelClaimAssessment)
        except ModelProviderError:
            self._record(result, status="failed")
            raise
        cited = set(parsed.supporting_evidence_ids + parsed.contradicting_evidence_ids)
        if not cited.issubset(known):
            self._record(result, status="failed")
            raise ModelProviderError("invented_evidence_id", "Hermes cited an unknown evidence ID")
        assessment = parsed.model_copy(update={"implementation": f"hermes:{result.model_id}"})
        self._record(result, status="ok")
        return assessment

    def _record(self, result, *, status: str) -> None:
        if self.repository is None:
            return
        provider, _, model = (result.model_id or "hermes:unknown").partition(":")
        usage = result.payload.get("usage") or {}
        self.repository.save_model_call(
            {
                "execution_id": self.execution_id,
                "role": "claim_assessor",
                "worker_mode": "hermes",
                "provider": result.payload.get("provider") or provider,
                "model": result.payload.get("model") or model,
                "input_tokens": usage.get("input_tokens") or usage.get("prompt_tokens"),
                "output_tokens": usage.get("output_tokens") or usage.get("completion_tokens"),
                "status": status,
            }
        )
