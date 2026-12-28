"""HTTP operational controls. Synthetic local traffic only."""

from __future__ import annotations

from evidenceops.api.middleware import reset_rate_windows
from evidenceops.config import get_settings


def test_health_returns_correlation_id(client) -> None:
    response = client.get("/health/live", headers={"X-Correlation-ID": "corr-test-1"})
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "corr-test-1"


def test_oversized_body_is_rejected(client, monkeypatch) -> None:
    monkeypatch.setenv("EVIDENCEOPS_MAX_REQUEST_BYTES", "1024")
    get_settings.cache_clear()
    response = client.post(
        "/api/v1/tasks",
        headers={
            "Authorization": "Bearer local-analyst-token",
            "Idempotency-Key": "oversize",
        },
        content=b"x" * 2048,
    )
    assert response.status_code == 413


def test_rate_limit_returns_429(client, monkeypatch) -> None:
    monkeypatch.setenv("EVIDENCEOPS_RATE_LIMIT_PER_MINUTE", "10")
    get_settings.cache_clear()
    reset_rate_windows()
    statuses = [client.get("/health/live").status_code for _ in range(12)]
    assert 429 in statuses
    reset_rate_windows()
    get_settings.cache_clear()


def test_empty_partition_query_returns_422(client) -> None:
    response = client.post(
        "/api/v1/tasks",
        headers={
            "Authorization": "Bearer local-analyst-token",
            "Idempotency-Key": "empty-partition",
        },
        json={
            "case_id": "SYN-042",
            "question": "Review synthetic case SYN-042.",
            "partition_queries": [""],
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"]


def test_metrics_include_latency_sli(client) -> None:
    client.get("/health/live")
    payload = client.get("/metrics").json()
    assert payload["redacted"] is True
    assert payload["sli_source"] == "in_process_local"
    assert payload["latency_ms"]["samples"] >= 1
    assert "local-analyst-token" not in str(payload)
