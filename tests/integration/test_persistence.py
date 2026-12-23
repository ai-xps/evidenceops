import os

import pytest
from sqlalchemy import text

from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope


def _postgres_url() -> str | None:
    return os.getenv("EVIDENCEOPS_TEST_POSTGRES_URL")


@pytest.mark.skipif(_postgres_url() is None, reason="Compose Postgres is not configured for this run")
def test_postgres_round_trip() -> None:
    url = _postgres_url()
    assert url
    init_engine(url)
    create_schema()
    with session_scope() as session:
        session.execute(text("SELECT 1"))
        repo = Repository(session)
        task = repo.create_task(
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=f"persist-{__import__('uuid').uuid4()}",
            case_id="SYN-042",
            claim_id="C-17",
            request_json={"case_id": "SYN-042"},
        )
        repo.transition(task, "queued", task.id)
        assert repo.get_task(task.id, "tenant-other") is None
        assert repo.get_task(task.id, "tenant-demo", owner_id="user-analyst") is not None


def test_sqlite_idempotency_and_tenancy() -> None:
    init_engine("sqlite+pysqlite:///:memory:")
    create_schema()
    with session_scope() as session:
        repo = Repository(session)
        repo.create_task(
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key="k1",
            case_id="SYN-042",
            claim_id=None,
            request_json={"case_id": "SYN-042"},
        )
        assert repo.get_task_by_idempotency("tenant-demo", "k1") is not None
        assert repo.get_task_by_idempotency("tenant-other", "k1") is None
