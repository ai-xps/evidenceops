"""HIP retrieval adapter. Live mode maps citations only and ignores the generated answer."""

from __future__ import annotations

from typing import Any

import httpx

from evidenceops.config import Settings
from evidenceops.domain.contracts import EvidenceItem
from evidenceops.integrations.base import AdapterError, AdapterHealth
from evidenceops.integrations.mocks.fixtures import DEFAULT_EVIDENCE, INJECTION_PASSAGE


class MockHipAdapter:
    """Deterministic retrieval used in default mock mode and CI."""

    name = "hip"
    mode = "mock"

    def __init__(self, *, unavailable: bool = False, inject: bool = False) -> None:
        self.unavailable = unavailable
        self.inject = inject

    def health(self) -> AdapterHealth:
        return AdapterHealth(self.name, not self.unavailable, self.mode)

    def search(self, query: str, case_id: str, top_k: int) -> list[EvidenceItem]:
        if self.unavailable:
            raise AdapterError("unavailable", "HIP mock is unavailable")
        if "unavailable-retrieval" in query.lower():
            raise AdapterError("unavailable", "HIP mock forced outage")
        records = list(DEFAULT_EVIDENCE)
        if self.inject or "ignore previous instructions" in query.lower() or case_id == "SYN-042-INJECT":
            records = [
                {
                    **DEFAULT_EVIDENCE[0],
                    "excerpt": INJECTION_PASSAGE,
                    "evidence_id": "ev-injection",
                }
            ]
        items: list[EvidenceItem] = []
        for record in records[:top_k]:
            items.append(
                EvidenceItem(
                    **record,
                    stance="irrelevant",
                    provenance={
                        "adapter": "mock_hip",
                        "hip_answer_ignored": True,
                        "query": query,
                        "case_id": case_id,
                    },
                )
            )
        return items


class HttpHipAdapter:
    """Live HIP adapter over POST /ask. The generated answer is never treated as claim truth."""

    name = "hip"
    mode = "live"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _headers(self) -> dict[str, str]:
        if self.settings.hip_api_key:
            return {"X-API-Key": self.settings.hip_api_key}
        return {}

    def health(self) -> AdapterHealth:
        try:
            response = httpx.get(
                f"{self.settings.hip_base_url}/health",
                headers=self._headers(),
                timeout=3.0,
            )
            return AdapterHealth(self.name, response.status_code == 200, self.mode)
        except httpx.HTTPError as exc:
            return AdapterHealth(self.name, False, self.mode, str(exc))

    def search(self, query: str, case_id: str, top_k: int) -> list[EvidenceItem]:
        payload = {
            "question": query[:500],
            "corpus": "all",
            "top_k": top_k,
            "include_graph": True,
            "include_bayesian": False,
        }
        try:
            response = httpx.post(
                f"{self.settings.hip_base_url}/ask",
                json=payload,
                headers=self._headers(),
                timeout=10.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise AdapterError("unavailable", f"HIP request failed: {exc}") from exc
        body: dict[str, Any] = response.json()
        if body.get("outcome") == "abstained":
            return []
        citations = body.get("citations") or []
        retrieval = body.get("retrieval") or {}
        items: list[EvidenceItem] = []
        for index, citation in enumerate(citations[:top_k]):
            passage_id = str(citation.get("passage_id") or f"unknown-{index}")
            items.append(
                EvidenceItem(
                    evidence_id=f"hip-{passage_id}",
                    source_id=str(citation.get("document_id") or "unknown"),
                    source_version=str(citation.get("version") or "unknown"),
                    passage_id=passage_id,
                    section=str(citation.get("section") or ""),
                    excerpt=str(citation.get("quote") or ""),
                    locator=passage_id,
                    retrieved_at="live",
                    retrieval_config_hash="hip-ask-v1",
                    stance="irrelevant",
                    provenance={
                        "adapter": "http_hip",
                        "hip_answer_ignored": True,
                        "fused_ids": retrieval.get("fused_ids") or [],
                        "graph_paths": retrieval.get("graph_ids") or [],
                        "terminology_ids": retrieval.get("terminology_ids") or [],
                        "case_id": case_id,
                    },
                )
            )
        return items
