# Operations

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`
- Metrics: `GET /metrics` — in-process counters only, tokens redacted, not a metrics backend. Policy denials and tool failures are counted.
- Traces: `GET /api/v1/tasks/{task_id}/trace`
- Operator API port: `8081`. Port `8080` is occupied on the authoring machine.
- Default unit-test checkpointer: in-memory. Compose API uses Postgres checkpoints.
- Live operator command: Compose Postgres, `EVIDENCEOPS_CHECKPOINTER=postgres`, live HIP/CTKG, API on `8081`, or `bash scripts/run_local_loop.sh`
- Durable review decisions persist before resume. Restart recovery drains resume-pending reviews.
- Restore drill: `uv run python scripts/restore_drill.py`
- Local ops drill: `uv run python scripts/ops_drill.py`
- HTTP controls: correlation IDs, request-size limit, and a per-minute rate limit
- Rollback: stop the API, restore the Postgres dump from the restore drill, start the previous process on `8081`
- Runbook: [RUNBOOK.md](RUNBOOK.md). Local SLIs: [SLI.md](SLI.md). Gates: [CAPABILITY_GATES.md](CAPABILITY_GATES.md)
- Logs are JSON. Token fields are redacted.
- Default terminology is CTKG `CTKG-ACS-0010`. `/health/ready` reports `terminology_mode`.
- Opt-in Snowstorm lookup: `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk`. Ready then requires HIP and Snowstorm. The path fails closed and does not fall back to CTKG. See [SNOMED_UK.md](SNOMED_UK.md).
- AWS remains prepare-only. See [AWS_STAGING.md](AWS_STAGING.md).

No production deployment is claimed.
