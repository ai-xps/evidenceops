"""HIP retrieval adapter. Live mode maps citations only and ignores the generated answer."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from evidenceops.config import Settings
from evidenceops.domain.contracts import EvidenceItem
from evidenceops.integrations.base import AdapterError, AdapterHealth
from evidenceops.integrations.mocks.fixtures import DEFAULT_EVIDENCE, INJECTION_PASSAGE
from evidenceops.integrations.payloads import optional_str, require_nonempty_str, require_object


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


def map_hip_ask_response(body: Any, *, case_id: str, top_k: int) -> list[EvidenceItem]:
    """Map a HIP /ask payload to cited passages. Invented identifiers are forbidden."""

    payload = require_object(body, "HIP")
    outcome = payload.get("outcome")
    if outcome not in {"answered", "abstained"}:
        raise AdapterError("malformed", "HIP outcome must be answered or abstained")
    if outcome == "abstained":
        return []
    citations = payload.get("citations")
    if citations is None:
        citations = []
    if not isinstance(citations, list):
        raise AdapterError("malformed", "HIP citations must be a list")
    retrieval = payload.get("retrieval") or {}
    if not isinstance(retrieval, dict):
        raise AdapterError("malformed", "HIP retrieval must be an object")
    retrieved_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    items: list[EvidenceItem] = []
    for citation in citations[:top_k]:
        citation_obj = require_object(citation, "HIP citation")
        passage_id = require_nonempty_str(citation_obj, "passage_id", "HIP citation")
        items.append(
            EvidenceItem(
                evidence_id=f"hip-{passage_id}",
                source_id=require_nonempty_str(citation_obj, "document_id", "HIP citation"),
                source_version=require_nonempty_str(citation_obj, "version", "HIP citation"),
                passage_id=passage_id,
                section=optional_str(citation_obj, "section", "HIP citation"),
                excerpt=require_nonempty_str(citation_obj, "quote", "HIP citation"),
                locator=passage_id,
                retrieved_at=retrieved_at,
                retrieval_config_hash="hip-ask-v1",
                stance="irrelevant",
                provenance={
                    "adapter": "http_hip",
                    "hip_answer_ignored": True,
                    "fused_ids": retrieval.get("fused_ids") or [],
                    "graph_paths": retrieval.get("graph_ids") or [],
                    "terminology_ids": retrieval.get("terminology_ids") or [],
                    "case_id": case_id,
                    "request_id": payload.get("request_id"),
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
        except httpx.TimeoutException as exc:
            raise AdapterError("timeout", f"HIP request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise AdapterError("unavailable", f"HIP request failed: {exc}") from exc
        try:
            body = response.json()
        except ValueError as exc:
            raise AdapterError("malformed", "HIP response was not JSON") from exc
        return map_hip_ask_response(body, case_id=case_id, top_k=top_k)
