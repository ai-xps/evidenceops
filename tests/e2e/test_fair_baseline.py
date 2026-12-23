"""Primary variant A must share the review path; A0 remains a labelled ablation."""

from __future__ import annotations

from evidenceops.api.deps import reset_task_service
from evidenceops.config import get_settings
from evidenceops.runtime import build_runtime, set_runtime

REVIEW_BODY = {
    "case_id": "SYN-042-REVIEW",
    "claim_id": "C-17",
    "question": "Review claim C-17 with a seeded verifier defect.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}


def _reset_variant(monkeypatch, variant: str) -> None:
    monkeypatch.setenv("EVIDENCEOPS_VARIANT", variant)
    get_settings.cache_clear()
    reset_task_service()
    set_runtime(build_runtime())


def test_variant_a_review_case_reaches_human_review(client, monkeypatch) -> None:
    _reset_variant(monkeypatch, "A")
    try:
        created = client.post(
            "/api/v1/tasks",
            json=REVIEW_BODY,
            headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "fair-a-review"},
        )
        assert created.status_code == 200, created.text
        body = created.json()
        assert body["status"] == "awaiting_review"
        assert body["result"]["outcome"] == "human_review_required"
        roles = body["result"]["execution_plan"]["roles_invoked"]
        assert "independent_verifier" in roles
        assert "claim_assessor" in roles
    finally:
        _reset_variant(monkeypatch, "C")


def test_a0_ablation_cannot_take_the_review_path(client, monkeypatch) -> None:
    _reset_variant(monkeypatch, "A0")
    try:
        created = client.post(
            "/api/v1/tasks",
            json=REVIEW_BODY,
            headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "ablation-a0-review"},
        )
        assert created.status_code == 200, created.text
        body = created.json()
        assert body["status"] != "awaiting_review"
        roles = body["result"]["execution_plan"]["roles_invoked"]
        assert "independent_verifier" not in roles
    finally:
        _reset_variant(monkeypatch, "C")
