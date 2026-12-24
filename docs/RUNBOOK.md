# Local runbook

Synthetic teaching service. Not clinically validated. Not for patient care.

## Start

```bash
docker compose up --build
```

The API listens on host port `8081`.

## Health

- `GET /health/live`
- `GET /health/ready`
- `GET /metrics`

## Backup and restore

```bash
uv run python scripts/restore_drill.py
uv run python scripts/ops_drill.py
```

## Rollback

1. Stop the API process.
2. Restore the dump from `var/evidenceops-restore.sql` into the local database if the drill produced one.
3. Start the previous image or process on `8081`.

## AWS

Do not apply Terraform. See [AWS_STAGING.md](AWS_STAGING.md).
