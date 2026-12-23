"""Deterministic provider double for contract tests. This is not a model-backed run."""

from __future__ import annotations

import json

from evidenceops.models.contracts import ModelRequest, ModelResponse
from evidenceops.models.provider import ModelProviderError


class FakeModelProvider:
    name = "fake"
    model = "fake-contract"

    def __init__(self, scripted: dict[str, dict] | None = None, *, error: str | None = None) -> None:
        self.scripted = scripted or {}
        self.error = error
        self.calls: list[ModelRequest] = []

    def complete(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        if self.error:
            raise ModelProviderError(self.error, f"fake provider {self.error}")
        payload = self.scripted.get(request.role) or _default_payload(request)
        if request.role == "claim_assessor" and "contradicting_evidence_ids" in payload:
            payload = dict(payload)
            ids = _evidence_ids(request)
            if ids and not payload.get("contradicting_evidence_ids"):
                payload["contradicting_evidence_ids"] = ids[:1]
                payload["claim_id"] = _claim_id(request) or payload.get("claim_id")
        return ModelResponse(
            provider=self.name,
            model=self.model,
            request_id=f"fake-{len(self.calls)}",
            finish_reason="stop",
            text=json.dumps(payload),
            input_tokens=12,
            output_tokens=24,
            latency_ms=1.0,
        )


def _claim_id(request: ModelRequest) -> str:
    user = request.messages[-1].content if request.messages else ""
    try:
        payload = json.loads(user)
        return str(payload.get("claim_id") or "")
    except json.JSONDecodeError:
        return ""


def _evidence_ids(request: ModelRequest) -> list[str]:
    user = request.messages[-1].content if request.messages else ""
    try:
        payload = json.loads(user)
    except json.JSONDecodeError:
        return []
    ids = []
    for item in payload.get("evidence") or []:
        if isinstance(item, dict) and item.get("evidence_id"):
            ids.append(str(item["evidence_id"]))
    return ids


def _default_payload(request: ModelRequest) -> dict:
    user = request.messages[-1].content if request.messages else ""
    if request.role == "evidence_researcher":
        return {"query": "chest pain acute coronary syndrome", "reason": "bounded retrieval rewrite"}
    if request.role == "terminology_analyst":
        return {"surface": "chest pain", "reason": "use the claim surface form"}
    if request.role == "claim_assessor":
        return {
            "claim_id": "C-17",
            "status": "contradicted",
            "supporting_evidence_ids": [],
            "contradicting_evidence_ids": [],
            "missing_evidence": [],
            "rationale": "Fake provider draft; citation IDs are filled by the worker from stored evidence.",
            "uncertainty": "medium",
            "limitations": ["fake provider, not a genuine model run"],
            "implementation": "fake_contract",
        }
    if request.role == "independent_verifier":
        return {
            "disposition": "accept",
            "defect_codes": [],
            "challenged_evidence_ids": [],
            "rationale": "Fake verifier draft for contract tests.",
        }
    return {"echo": user[:80]}
