"""Optional live HIP/CTKG checks. Skipped unless the local services are healthy."""

from __future__ import annotations

import pytest

from evidenceops.config import Settings
from evidenceops.integrations.ctkg import HttpCtkgAdapter
from evidenceops.integrations.hip import HttpHipAdapter

pytestmark = pytest.mark.live

SYN042_REVIEW_QUESTION = (
    "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported."
)
C17_CLAIM = "Chest pain is a descendant of acute coronary syndrome."


def _settings() -> Settings:
    return Settings()


def _require_live() -> tuple[HttpHipAdapter, HttpCtkgAdapter]:
    settings = _settings()
    hip = HttpHipAdapter(settings)
    ctkg = HttpCtkgAdapter(settings)
    hip_health = hip.health()
    ctkg_health = ctkg.health()
    if not hip_health.available or not ctkg_health.available:
        pytest.skip(
            "live HIP/CTKG blocked: "
            f"hip_available={hip_health.available} ctkg_available={ctkg_health.available}"
        )
    return hip, ctkg


def test_live_hip_review_question_returns_retrieve_citations() -> None:
    hip, _ctkg = _require_live()
    items = hip.search(SYN042_REVIEW_QUESTION, "SYN-042", 5)
    # Live HIP POST /retrieve returns passages even when /ask would abstain on weak_support.
    # Ranking still follows fusion, so this meta-review wording is not a claim-text query.
    assert items, "live HIP /retrieve should return versioned passages for the SYN-042 review question"
    for item in items:
        assert item.source_id
        assert item.source_version
        assert item.passage_id
        assert item.excerpt
        assert item.provenance["adapter"] == "http_hip"
        assert item.provenance["hip_answer_ignored"] is True
        assert item.provenance.get("hip_route") == "retrieve"


def test_live_hip_claim_query_returns_versioned_citations_and_ignores_answer() -> None:
    hip, _ctkg = _require_live()
    items = hip.search(C17_CLAIM, "SYN-042", 5)
    assert items, "live HIP should retrieve the synthetic ACS passage for the C-17 claim text"
    assert any(item.source_id == "northmere-acs-chest-pain" for item in items)
    assert any("not a descendant of acute coronary" in item.excerpt.lower() for item in items)
    for item in items:
        assert item.source_id
        assert item.source_version
        assert item.passage_id
        assert item.excerpt
        assert item.provenance["adapter"] == "http_hip"
        assert item.provenance["hip_answer_ignored"] is True
        assert item.provenance.get("hip_route") == "retrieve"
        assert item.source_id != "unknown"
        assert item.source_version != "unknown"


def test_live_ctkg_normalises_chest_pain_without_inventing_candidates() -> None:
    _hip, ctkg = _require_live()
    result = ctkg.resolve("chest pain")
    assert result.candidates == []
    assert result.provenance["candidates_invented"] is False
    if result.outcome == "matched":
        assert result.selected_concept_id
        assert result.coding is not None
        assert result.release_id
    else:
        assert result.outcome == "abstained"
        assert result.selected_concept_id is None


def test_live_ctkg_release_mismatch_abstains() -> None:
    _hip, ctkg = _require_live()
    result = ctkg.resolve("chest pain", release_id="synthetic-acs-1999.01.1")
    assert result.outcome == "abstained"
    assert result.selected_concept_id is None
