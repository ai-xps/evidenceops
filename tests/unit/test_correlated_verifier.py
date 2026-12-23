"""Same-model verifier cannot clear deterministic seeded-defect gates."""

from __future__ import annotations

from evidenceops.api.deps import reset_task_service
from evidenceops.config import get_settings
from evidenceops.runtime import build_runtime, set_runtime


def test_fake_verifier_accept_does_not_clear_seeded_review_defect(client, monkeypatch) -> None:
    monkeypatch.setenv("EVIDENCEOPS_WORKER_MODE", "native_model")
    monkeypatch.setenv("EVIDENCEOPS_MODEL_PROVIDER", "fake")
    monkeypatch.setenv("EVIDENCEOPS_MODEL_NAME", "fake-contract")
    get_settings.cache_clear()
    reset_task_service()
    set_runtime(build_runtime())
    created = client.post(
        "/api/v1/tasks",
        json={
            "case_id": "SYN-042-REVIEW",
            "claim_id": "C-17",
            "question": "Review claim C-17 with a seeded verifier defect.",
            "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
        },
        headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "corr-review"},
    )
    assert created.status_code == 200, created.text
    assert created.json()["status"] == "awaiting_review"
    monkeypatch.setenv("EVIDENCEOPS_WORKER_MODE", "offline_mock")
    monkeypatch.delenv("EVIDENCEOPS_MODEL_PROVIDER", raising=False)
    monkeypatch.delenv("EVIDENCEOPS_MODEL_NAME", raising=False)
    get_settings.cache_clear()
    reset_task_service()
    set_runtime(build_runtime())
