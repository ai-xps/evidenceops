"""Native worker path with the fake provider. This is not a genuine model-backed score."""

from __future__ import annotations

from evidenceops.api.deps import reset_task_service
from evidenceops.config import get_settings
from evidenceops.runtime import build_runtime, set_runtime


def test_fake_native_runtime_records_provider_identity(client, monkeypatch) -> None:
    monkeypatch.setenv("EVIDENCEOPS_WORKER_MODE", "native_model")
    monkeypatch.setenv("EVIDENCEOPS_MODEL_PROVIDER", "fake")
    monkeypatch.setenv("EVIDENCEOPS_MODEL_NAME", "fake-contract")
    get_settings.cache_clear()
    reset_task_service()
    set_runtime(build_runtime())
    response = client.post(
        "/api/v1/tasks",
        json={
            "case_id": "SYN-042",
            "claim_id": "C-17",
            "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
            "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
        },
        headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "native-fake-1"},
    )
    assert response.status_code == 200, response.text
    body = response.json()["result"]
    runtime_ids = body["execution_plan"]["model_runtime_ids"]
    assert runtime_ids != ["offline_mock"]
    assert any("fake" in item for item in runtime_ids)
    trace = client.get(
        f"/api/v1/tasks/{response.json()['task_id']}/trace",
        headers={"Authorization": "Bearer local-analyst-token"},
    )
    assert trace.json()["model_calls"]
    get_settings.cache_clear()
    reset_task_service()
