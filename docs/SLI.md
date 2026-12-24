# Local SLIs

These indicators are measured on the local process. They are not AWS production SLOs. RTO and RPO are not invented here.

| Indicator | Source | Local target for this teaching service |
| --- | --- | --- |
| Liveness | `GET /health/live` | HTTP 200 |
| Readiness | `GET /health/ready` | `ready` in mock mode |
| Request latency | `/metrics` `latency_ms` | Record p50 and p95 from the local drill |
| Error rate | `/metrics` `http_5xx` | Zero unexpected 5xx on the bounded load |
| Restore | `scripts/restore_drill.py` | Dump restores into `evidenceops_restore` when Postgres is up |
| Restart recovery | Postgres checkpointer tests | Resume-pending reviews drain after restart |

Local drill on 24 December 2026, TestClient only, not a network or AWS measurement:

- 40/40 `/health/live` requests succeeded
- p50 `0.222` ms, p95 `0.28` ms, max `0.401` ms
- Restore recovered 17 tables into `evidenceops_restore`

A later AWS deployment must re-measure these on the deployed service before any operations score moves.
