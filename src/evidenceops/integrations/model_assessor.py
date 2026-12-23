"""Model-backed claim assessor. Fail closed; never silently use the reference assessor."""

from __future__ import annotations

import json

from evidenceops.domain.contracts import ClaimAssessment, EvidenceItem, TerminologyResolution
from evidenceops.models.contracts import ModelMessage, ModelRequest
from evidenceops.models.prompts import PROMPT_VERSION, build_messages, prompt_hash
from evidenceops.models.provider import ModelProvider, ModelProviderError
from evidenceops.models.schemas import ModelClaimAssessment
from evidenceops.models.structured import complete_structured
from evidenceops.persistence.repositories import Repository


class ModelClaimAssessor:
    implementation = "native_model"

    def __init__(
        self,
        provider: ModelProvider,
        *,
        repository: Repository | None = None,
        execution_id: str = "",
        worker_mode: str = "native_model",
    ) -> None:
        self.provider = provider
        self.repository = repository
        self.execution_id = execution_id
        self.worker_mode = worker_mode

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
        request = ModelRequest(
            role="claim_assessor",
            prompt_version=PROMPT_VERSION,
            messages=[ModelMessage.model_validate(item) for item in build_messages("claim_assessor", json.dumps(payload))],
        )
        try:
            parsed, response = complete_structured(self.provider, request, ModelClaimAssessment)
        except ModelProviderError:
            self._record(None, status="failed", role="claim_assessor")
            raise
        cited = set(parsed.supporting_evidence_ids + parsed.contradicting_evidence_ids)
        if not cited.issubset(known):
            self._record(response, status="failed", role="claim_assessor")
            raise ModelProviderError("invented_evidence_id", "model cited an unknown evidence ID")
        assessment = parsed.model_copy(update={"implementation": f"{self.worker_mode}:{response.provider}:{response.model}"})
        self._record(response, status="ok", role="claim_assessor")
        return assessment

    def _record(self, response, *, status: str, role: str) -> None:
        if self.repository is None:
            return
        self.repository.save_model_call(
            {
                "execution_id": self.execution_id,
                "role": role,
                "worker_mode": self.worker_mode,
                "provider": getattr(response, "provider", getattr(self.provider, "name", "")),
                "model": getattr(response, "model", getattr(self.provider, "model", "")),
                "prompt_version": PROMPT_VERSION,
                "prompt_hash": prompt_hash(role),
                "request_id": getattr(response, "request_id", ""),
                "finish_reason": getattr(response, "finish_reason", ""),
                "input_tokens": getattr(response, "input_tokens", None),
                "output_tokens": getattr(response, "output_tokens", None),
                "latency_ms": getattr(response, "latency_ms", 0.0),
                "retries": getattr(response, "retries", 0),
                "status": status,
            }
        )
