"""Shared fixtures. Default tests use SQLite and mock adapters."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

os.environ["EVIDENCEOPS_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["EVIDENCEOPS_INTEGRATION_MODE"] = "mock"
os.environ["EVIDENCEOPS_CHECKPOINTER"] = "memory"
os.environ["EVIDENCEOPS_VARIANT"] = "C"
os.environ["EVIDENCEOPS_WORKER_MODE"] = "offline_mock"

from evidenceops.api.app import create_app  # noqa: E402
from evidenceops.api.deps import reset_task_service  # noqa: E402
from evidenceops.config import get_settings  # noqa: E402
from evidenceops.persistence.session import create_schema, init_engine  # noqa: E402
from evidenceops.runtime import build_runtime, set_runtime  # noqa: E402


@pytest.fixture
def app():
    get_settings.cache_clear()
    reset_task_service()
    init_engine("sqlite+pysqlite:///:memory:")
    create_schema()
    set_runtime(build_runtime())
    return create_app(database_url="sqlite+pysqlite:///:memory:")


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def analyst_headers():
    return {
        "Authorization": "Bearer local-analyst-token",
        "Idempotency-Key": "test-key",
    }


@pytest.fixture
def reviewer_headers():
    return {"Authorization": "Bearer local-reviewer-token"}


@pytest.fixture
def other_headers():
    return {"Authorization": "Bearer local-other-token"}
