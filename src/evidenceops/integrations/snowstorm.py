"""Opt-in UK SNOMED adapter. Fail closed. Never fall back to CTKG."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from evidenceops.config import Settings
from evidenceops.domain.contracts import Coding, TerminologyResolution
from evidenceops.integrations.base import AdapterError, AdapterHealth

SNOMED_SYSTEM = "http://snomed.info/sct"
TEACHING_KEYS = (
    "chest-pain",
    "acute-coronary-syndrome",
    "stemi",
    "nstemi",
    "unstable-angina",
    "radiation-to-arm",
    "dyspnoea",
    "diaphoresis",
    "electrocardiogram",
    "troponin",
)


def _abstain(
    surface: str,
    release_id: str,
    reason: str,
    *,
    detail: str = "",
) -> TerminologyResolution:
    return TerminologyResolution(
        query=surface,
        release_id=release_id or "unconfirmed",
        outcome="abstained",
        candidates=[],
        ambiguity=reason == "ambiguous_candidates",
        abstain_reason=reason,  # type: ignore[arg-type]
        audit_rule_id="rule:snomed-uk-v1",
        provenance={
            "adapter": "snowstorm_uk",
            "candidates_invented": False,
            "detail": detail,
        },
    )


def load_local_map(path: str) -> dict[str, dict[str, Any]]:
    """Load the local ACS map. The file stays outside the public tree."""

    if not path:
        return {}
    map_path = Path(path).expanduser()
    if not map_path.is_file():
        return {}
    payload = json.loads(map_path.read_text(encoding="utf-8"))
    rows = payload.get("rows") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        return {}
    mapped: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        key = str(row.get("teaching_key") or "").strip()
        if key:
            mapped[key] = row
    return mapped


class HttpSnowstormAdapter:
    """Resolve teaching surfaces through local Snowstorm and the local ACS map."""

    name = "snowstorm"
    mode = "snomed_uk"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def health(self) -> AdapterHealth:
        try:
            response = httpx.get(f"{self.settings.snowstorm_base_url}/actuator/health", timeout=3.0)
            if response.status_code != 200:
                response = httpx.get(f"{self.settings.snowstorm_base_url}/fhir", timeout=3.0)
            available = response.status_code == 200
            return AdapterHealth(self.name, available, self.mode)
        except httpx.HTTPError as exc:
            return AdapterHealth(self.name, False, self.mode, str(exc))

    def _release_id(self) -> str:
        configured = self.settings.evidenceops_snomed_release_path.strip()
        if configured:
            path = Path(configured).expanduser()
            if path.is_file():
                return path.read_text(encoding="utf-8").strip()
        return ""

    def resolve(self, surface: str, release_id: str | None = None) -> TerminologyResolution:
        observed_release = self._release_id()
        if not observed_release:
            return _abstain(surface, release_id or "", "provenance_missing", detail="release_unconfirmed")
        if release_id and release_id != observed_release:
            return _abstain(surface, release_id, "release_mismatch", detail=observed_release)
        local_map = load_local_map(self.settings.evidenceops_snomed_map_path)
        if not local_map:
            return _abstain(surface, observed_release, "mapping_not_accepted", detail="local_map_missing")
        key = _teaching_key(surface)
        if key is None:
            return _abstain(surface, observed_release, "unknown_span")
        row = local_map.get(key)
        if row is None:
            return _abstain(surface, observed_release, "mapping_not_accepted", detail=key)
        accepted = row.get("accepted_sctids") or []
        candidate_count = row.get("candidate_count")
        if not isinstance(accepted, list):
            return _abstain(surface, observed_release, "mapping_not_accepted", detail=key)
        if len(accepted) > 1 or (isinstance(candidate_count, int) and candidate_count > 1):
            return _abstain(surface, observed_release, "ambiguous_candidates", detail=key)
        if len(accepted) != 1:
            return _abstain(surface, observed_release, "mapping_not_accepted", detail=key)
        if not self.health().available:
            raise AdapterError("unavailable", "Snowstorm is unavailable")
        sctid = str(accepted[0])
        lookup = self._lookup(sctid)
        if lookup is None:
            return _abstain(surface, observed_release, "unknown_span", detail="lookup_failed")
        if lookup.get("inactive") is True:
            return _abstain(surface, observed_release, "inactive_concept")
        display = str(lookup.get("display") or row.get("preferred_term") or "")
        if not display:
            return _abstain(surface, observed_release, "provenance_missing", detail="display_missing")
        return TerminologyResolution(
            query=surface,
            release_id=observed_release,
            outcome="matched",
            selected_concept_id=sctid,
            coding=Coding(system=SNOMED_SYSTEM, code=sctid, display=display, key=key),
            candidates=[],
            qualifiers=[],
            ambiguity=False,
            audit_rule_id="rule:snomed-uk-v1",
            provenance={
                "adapter": "snowstorm_uk",
                "edition": self.settings.snowstorm_edition,
                "branch": self.settings.snowstorm_branch,
                "release_id": observed_release,
                "candidates_invented": False,
            },
        )

    def _fhir_version(self) -> str:
        configured = self.settings.snowstorm_fhir_version.strip()
        if configured:
            return configured
        try:
            edition = httpx.get(
                f"{self.settings.snowstorm_base_url}/codesystems/{self.settings.snowstorm_edition}",
                timeout=5.0,
            )
            edition.raise_for_status()
            effective = str((edition.json().get("latestVersion") or {}).get("effectiveDate") or "")
            bundle = httpx.get(
                f"{self.settings.snowstorm_base_url}/fhir/CodeSystem",
                timeout=5.0,
                headers={"Accept": "application/fhir+json"},
            )
            bundle.raise_for_status()
        except (httpx.HTTPError, ValueError, TypeError):
            return ""
        matches: list[str] = []
        for entry in bundle.json().get("entry") or []:
            resource = entry.get("resource") if isinstance(entry, dict) else None
            if not isinstance(resource, dict):
                continue
            version = str(resource.get("version") or "")
            if effective and version.endswith(f"/version/{effective}"):
                matches.append(version)
        if len(matches) == 1:
            return matches[0]
        return ""

    def _lookup(self, sctid: str) -> dict[str, Any] | None:
        version = self._fhir_version()
        if not version:
            return None
        query = urlencode(
            {
                "system": SNOMED_SYSTEM,
                "code": sctid,
                "version": version,
            }
        )
        url = f"{self.settings.snowstorm_base_url}/fhir/CodeSystem/$lookup?{query}"
        try:
            response = httpx.get(url, timeout=8.0, headers={"Accept": "application/fhir+json"})
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError):
            return None
        display = ""
        inactive = False
        for item in body.get("parameter") or []:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            if name == "display":
                display = str(item.get("valueString") or "")
            if name == "inactive":
                inactive = bool(item.get("valueBoolean"))
        return {"display": display, "inactive": inactive}


def _teaching_key(surface: str) -> str | None:
    lowered = " ".join(surface.strip().lower().split())
    aliases = {
        "chest pain": "chest-pain",
        "acs": "acute-coronary-syndrome",
        "acute coronary syndrome": "acute-coronary-syndrome",
        "stemi": "stemi",
        "nstemi": "nstemi",
        "unstable angina": "unstable-angina",
        "radiation to arm": "radiation-to-arm",
        "dyspnoea": "dyspnoea",
        "dyspnea": "dyspnoea",
        "diaphoresis": "diaphoresis",
        "ecg": "electrocardiogram",
        "electrocardiogram": "electrocardiogram",
        "troponin": "troponin",
    }
    if lowered in aliases:
        return aliases[lowered]
    for phrase, key in aliases.items():
        if phrase in lowered:
            return key
    return None
