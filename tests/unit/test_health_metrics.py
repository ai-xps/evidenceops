"""Ready and metrics surfaces stay mode-aware and redacted."""

from __future__ import annotations

from evidenceops.observability.metrics import inc, public_snapshot


def test_ready_reports_ctkg_by_default(client) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["terminology_mode"] == "ctkg"
    assert body["status"] == "ready"
    assert "ctkg" in body
    assert "snowstorm" not in body


def test_ready_reports_snowstorm_in_live_snomed_mode(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from evidenceops.api.app import create_app
    from evidenceops.api.deps import reset_task_service
    from evidenceops.config import Settings, get_settings
    from evidenceops.integrations.base import AdapterHealth
    from evidenceops.persistence.session import create_schema, init_engine
    from evidenceops.runtime import Runtime, set_runtime

    class _Hip:
        def health(self):
            return AdapterHealth("hip", True, "live")

    class _Snowstorm:
        def health(self):
            return AdapterHealth("snowstorm", True, "snomed_uk")

    settings = Settings(
        evidenceops_integration_mode="live",
        evidenceops_terminology_mode="snomed_uk",
        evidenceops_database_url="sqlite+pysqlite:///:memory:",
        evidenceops_checkpointer="memory",
    )
    get_settings.cache_clear()
    reset_task_service()
    init_engine(settings.evidenceops_database_url)
    create_schema()
    set_runtime(
        Runtime(
            settings=settings,
            hip=_Hip(),
            ctkg=_Snowstorm(),
            assessor=object(),
            cache=__import__("evidenceops.application.graph.cache", fromlist=["ProvenanceCache"]).ProvenanceCache(30),
        )
    )
    monkeypatch.setenv("EVIDENCEOPS_INTEGRATION_MODE", "live")
    monkeypatch.setenv("EVIDENCEOPS_TERMINOLOGY_MODE", "snomed_uk")
    app = create_app(database_url=settings.evidenceops_database_url)
    set_runtime(
        Runtime(
            settings=settings,
            hip=_Hip(),
            ctkg=_Snowstorm(),
            assessor=object(),
            cache=__import__("evidenceops.application.graph.cache", fromlist=["ProvenanceCache"]).ProvenanceCache(30),
        )
    )
    with TestClient(app) as client:
        body = client.get("/health/ready").json()
    assert body["terminology_mode"] == "snomed_uk"
    assert body["snowstorm"]["available"] is True
    assert "ctkg" not in body
    assert body["status"] == "ready"


def test_metrics_snapshot_is_redacted(client) -> None:
    inc("tasks_finished")
    inc("local-analyst-token")
    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["redacted"] is True
    assert "local-analyst-token" not in str(body)
    assert "local-reviewer-token" not in str(body)
    assert body["clinical_use"] is False
    snapshot = public_snapshot()
    assert "local-analyst-token" not in snapshot["counters"]
