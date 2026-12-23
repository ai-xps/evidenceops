"""CTKG adapter. Live /normalise has no candidates; abstention never selects a concept."""

from __future__ import annotations

from typing import Any

import httpx

from evidenceops.config import Settings
from evidenceops.domain.contracts import Coding, Qualifier, TerminologyResolution
from evidenceops.integrations.base import AdapterError, AdapterHealth
from evidenceops.integrations.mocks.fixtures import CTKG_RELEASE, FHIR_SYSTEM


def _map_normalise(surface: str, body: dict[str, Any], adapter: str) -> TerminologyResolution:
    outcome = body.get("outcome") or "abstained"
    coding_raw = body.get("coding")
    coding = Coding.model_validate(coding_raw) if coding_raw else None
    abstain_reason = body.get("abstain_reason")
    selected = coding.code if outcome == "matched" and coding is not None else None
    qualifiers = [Qualifier.model_validate(item) for item in body.get("qualifiers") or []]
    return TerminologyResolution(
        query=surface,
        release_id=str(body.get("release_id") or CTKG_RELEASE),
        outcome=outcome,  # type: ignore[arg-type]
        selected_concept_id=selected,
        coding=coding if outcome == "matched" else None,
        candidates=[],
        qualifiers=qualifiers,
        ambiguity=abstain_reason == "ambiguous_candidates",
        abstain_reason=abstain_reason,
        audit_rule_id=str(body.get("audit_rule_id") or ""),
        provenance={"adapter": adapter, "candidates_invented": False},
    )


class MockCtkgAdapter:
    name = "ctkg"
    mode = "mock"

    def health(self) -> AdapterHealth:
        return AdapterHealth(self.name, True, self.mode)

    def resolve(self, surface: str, release_id: str | None = None) -> TerminologyResolution:
        if release_id and release_id != CTKG_RELEASE:
            return TerminologyResolution(
                query=surface,
                release_id=release_id,
                outcome="abstained",
                candidates=[],
                ambiguity=False,
                abstain_reason="release_mismatch",
                audit_rule_id="rule:normalise-v1",
                provenance={"adapter": "mock_ctkg"},
            )
        lowered = surface.strip().lower()
        if "???" in surface or "ambiguous" in lowered:
            reason = "qualifier_unparsed" if "???" in surface else "ambiguous_candidates"
            return TerminologyResolution(
                query=surface,
                release_id=CTKG_RELEASE,
                outcome="abstained",
                candidates=[],
                ambiguity=reason == "ambiguous_candidates",
                abstain_reason=reason,  # type: ignore[arg-type]
                audit_rule_id="rule:normalise-v1",
                provenance={"adapter": "mock_ctkg"},
            )
        if "chest pain" in lowered or lowered in {"acs", "acute coronary syndrome"}:
            code = "CTKG-ACS-0010" if "chest pain" in lowered else "CTKG-ACS-0001"
            display = "Chest pain" if code == "CTKG-ACS-0010" else "Acute coronary syndrome"
            key = "chest-pain" if code == "CTKG-ACS-0010" else "acute-coronary-syndrome"
            return TerminologyResolution(
                query=surface,
                release_id=CTKG_RELEASE,
                outcome="matched",
                selected_concept_id=code,
                coding=Coding(system=FHIR_SYSTEM, code=code, display=display, key=key),
                candidates=[],
                qualifiers=[],
                ambiguity=False,
                audit_rule_id="rule:normalise-v1",
                provenance={"adapter": "mock_ctkg", "concept_key": f"concept:{key}"},
            )
        return TerminologyResolution(
            query=surface,
            release_id=CTKG_RELEASE,
            outcome="abstained",
            candidates=[],
            ambiguity=False,
            abstain_reason="unknown_span",
            audit_rule_id="rule:normalise-v1",
            provenance={"adapter": "mock_ctkg"},
        )


class HttpCtkgAdapter:
    name = "ctkg"
    mode = "live"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _headers(self) -> dict[str, str]:
        if self.settings.ctkg_api_key:
            return {"X-API-Key": self.settings.ctkg_api_key}
        return {}

    def health(self) -> AdapterHealth:
        try:
            response = httpx.get(
                f"{self.settings.ctkg_base_url}/health",
                headers=self._headers(),
                timeout=3.0,
            )
            return AdapterHealth(self.name, response.status_code == 200, self.mode)
        except httpx.HTTPError as exc:
            return AdapterHealth(self.name, False, self.mode, str(exc))

    def resolve(self, surface: str, release_id: str | None = None) -> TerminologyResolution:
        payload: dict[str, Any] = {"surface": surface}
        if release_id:
            payload["release_id"] = release_id
        try:
            response = httpx.post(
                f"{self.settings.ctkg_base_url}/normalise",
                json=payload,
                headers=self._headers(),
                timeout=5.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise AdapterError("unavailable", f"CTKG request failed: {exc}") from exc
        mapped = _map_normalise(surface, response.json(), "http_ctkg")
        if mapped.outcome == "matched" and mapped.coding is not None:
            try:
                concept = httpx.get(
                    f"{self.settings.ctkg_base_url}/concepts/{mapped.coding.code}",
                    headers=self._headers(),
                    timeout=5.0,
                )
                if concept.status_code == 200 and concept.json().get("active") is False:
                    return mapped.model_copy(
                        update={
                            "outcome": "abstained",
                            "selected_concept_id": None,
                            "coding": None,
                            "abstain_reason": "inactive_concept",
                        }
                    )
            except httpx.HTTPError:
                mapped.provenance["concept_lookup"] = "unavailable"
        return mapped
