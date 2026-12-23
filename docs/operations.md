# Operations

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`
- Traces: `GET /api/v1/tasks/{task_id}/trace`
- Default unit-test checkpointer: in-memory. Compose API uses Postgres checkpoints.
- Durable review decisions persist before resume. Restart recovery drains resume-pending reviews.
- Restore drill: `uv run python scripts/restore_drill.py`
- Logs are JSON. Token fields are redacted.

No production deployment is claimed.
