"""Optional live C-17 review against local HIP and CTKG. Skipped if those services are down."""

from __future__ import annotations

import pytest

from evidenceops.api.deps import reset_task_service
from evidenceops.config import Settings, get_settings
from evidenceops.integrations.ctkg import HttpCtkgAdapter
from evidenceops.integrations.hip import HttpHipAdapter
from evidenceops.runtime import build_runtime, set_runtime

pytestmark = pytest.mark.live

C17 = {
    "case_id": "SYN-042",
    "claim_id": "C-17",
    "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}


def _require_live() -> None:
    settings = Settings()
    hip = HttpHipAdapter(settings)
    ctkg = HttpCtkgAdapter(settings)
    hip_health = hip.health()
    ctkg_health = ctkg.health()
    if not hip_health.available or not ctkg_health.available:
        pytest.skip(
            "live HIP/CTKG blocked: "
            f"hip_available={hip_health.available} ctkg_available={ctkg_health.available}"
        )


def test_live_c17_review_retrieves_with_claim_text(client, monkeypatch) -> None:
    _require_live()
    monkeypatch.setenv("EVIDENCEOPS_INTEGRATION_MODE", "live")
    get_settings.cache_clear()
    reset_task_service()
    set_runtime(build_runtime())
    try:
        response = client.post(
            "/api/v1/tasks",
            json=C17,
            headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "live-c17"},
        )
        assert response.status_code == 200, response.text
        result = response.json()["result"]
        assert result["citations"], "live C-17 should retrieve HIP citations when the query is the claim text"
        assert result["outcome"] == "contradicted"
        for citation in result["citations"]:
            assert citation["source_id"]
            assert citation["source_version"]
            assert citation["passage_id"]
            assert citation["excerpt"]
            assert citation["provenance"]["adapter"] == "http_hip"
            assert citation["provenance"]["hip_answer_ignored"] is True
            assert citation["source_id"] != "unknown"
        trace = client.get(
            f"/api/v1/tasks/{response.json()['task_id']}/trace",
            headers={"Authorization": "Bearer local-analyst-token"},
        )
        assert trace.status_code == 200, trace.text
        evidence_steps = [step for step in trace.json()["steps"] if step.get("node") == "evidence_researcher"]
        assert evidence_steps
        assert evidence_steps[0]["detail"]["query"] == C17["claim_text"]
        assert result["safety"]["clinical_use"] is False
        assert result["terminology"]["candidates"] == []
    finally:
        monkeypatch.setenv("EVIDENCEOPS_INTEGRATION_MODE", "mock")
        get_settings.cache_clear()
        reset_task_service()
        set_runtime(build_runtime())
