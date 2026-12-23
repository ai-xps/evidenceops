# Operations

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`
- Traces: `GET /api/v1/tasks/{task_id}/trace`
- Default checkpointer: in-memory. Set `EVIDENCEOPS_CHECKPOINTER=postgres` only with Compose Postgres.
- Restore drill: `uv run python scripts/restore_drill.py`
- Logs are JSON. Token fields are redacted.

No production deployment is claimed.
