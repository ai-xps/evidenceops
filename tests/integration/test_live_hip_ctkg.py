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


def test_live_hip_review_question_abstains_without_invented_citations() -> None:
    hip, _ctkg = _require_live()
    items = hip.search(SYN042_REVIEW_QUESTION, "SYN-042", 5)
    # Live HIP /ask abstains on the meta-review question (weak_support). Empty is fail-closed.
    assert items == []


def test_live_hip_claim_query_returns_versioned_citations_and_ignores_answer() -> None:
    hip, _ctkg = _require_live()
    items = hip.search(C17_CLAIM, "SYN-042", 5)
    assert items, "live HIP should retrieve the synthetic ACS passage for the C-17 claim text"
    for item in items:
        assert item.source_id
        assert item.source_version
        assert item.passage_id
        assert item.excerpt
        assert item.provenance["adapter"] == "http_hip"
        assert item.provenance["hip_answer_ignored"] is True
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
