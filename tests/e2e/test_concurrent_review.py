"""Concurrent reviewer decisions must keep a single durable outcome."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text

from evidenceops.api.app import create_app
from evidenceops.api.deps import reset_task_service
from evidenceops.config import get_settings
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime

REVIEW_BODY = {
    "case_id": "SYN-042-REVIEW",
    "claim_id": "C-17",
    "question": "Review claim C-17 with a seeded verifier defect.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}


def _file_client(db_path: Path) -> TestClient:
    url = f"sqlite+pysqlite:///{db_path}"
    get_settings.cache_clear()
    reset_task_service()
    init_engine(url)
    create_schema()
    set_runtime(build_runtime())
    return TestClient(create_app(database_url=url))


def test_concurrent_conflicting_decisions_keep_one_row(tmp_path: Path) -> None:
    db_path = tmp_path / "concurrent-review.db"
    with _file_client(db_path) as client:
        created = client.post(
            "/api/v1/tasks",
            json=REVIEW_BODY,
            headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "concurrent-review"},
        )
        assert created.status_code == 200, created.text
        task_id = created.json()["task_id"]
        listing = client.get("/api/v1/reviews", headers={"Authorization": "Bearer local-reviewer-token"})
        review_id = listing.json()["reviews"][0]["review_id"]

        def _decide(decision: str, rationale: str) -> int:
            response = client.post(
                f"/api/v1/reviews/{review_id}/decision",
                json={"decision": decision, "rationale": rationale},
                headers={"Authorization": "Bearer local-reviewer-token"},
            )
            return response.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(_decide, "approve", "Concurrent synthetic approval.")
            second = pool.submit(_decide, "decline", "Concurrent synthetic decline.")
            statuses = sorted([first.result(), second.result()])

        assert statuses == [200, 409]
        task = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": "Bearer local-analyst-token"})
        assert task.status_code == 200
        assert task.json()["status"] in {"completed", "abstained"}
        with session_scope() as session:
            decisions = session.execute(
                text("SELECT count(*) FROM review_decisions WHERE review_id = :review_id"),
                {"review_id": review_id},
            ).scalar()
        assert decisions == 1
