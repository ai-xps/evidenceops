# Environment

Recorded 23 December 2026 during the M0 re-audit. Secret values were not printed.

## Host

| Item | Value |
| --- | --- |
| Machine | Apple M5 Max, arm64 |
| OS | macOS, Darwin 27.3.0 |
| Free disk on data volume | about 896 GiB |

## EvidenceOps runtime

| Item | Value |
| --- | --- |
| Required Python | 3.12 |
| Project interpreter | `.venv` Python 3.12 |
| Shell `python3` | 3.12.13 |
| `uv` | 0.11.21 |
| Package manager | `uv sync --extra dev` |
| Default worker mode | `offline_mock` |
| Default checkpointer | `memory` |
| Default integration mode | `mock` |

## Containers and database

| Item | Value |
| --- | --- |
| Docker | 29.5.3 |
| Compose | v5.1.4 |
| Postgres | `09-evidenceops-postgres-1`, healthy, host port 5433 |
| Alembic head | `0002_review_durability` |

## Local model runtimes

| Runtime | Status |
| --- | --- |
| Ollama | present, HTTP 200 on `127.0.0.1:11434` |
| Ollama models seen | `gemma3:4b`, `gpt-oss:20b`, `qwen3:8b`, and others |
| MLX / MLX-LM on host Python | 0.31.2 / 0.31.3, GPU available |
| MLX in EvidenceOps venv | absent |
| `mlx_lm.server` | installed, not listening during M0 |
| LM Studio | listening on `127.0.0.1:1234`; unused by EvidenceOps |

## Hermes

| Item | Value |
| --- | --- |
| CLI | `/Users/ante/.local/bin/hermes` |
| Version | Hermes Agent v0.17.0 (2026.6.19) |
| Checkout | `/Users/ante/.hermes/hermes-agent` at `0e87c0a41b6d` |
| Hermes Python | 3.11.15 |
| Global provider | `nous` |
| Nous auth | `invalid_grant`, relogin required |
| Dedicated worker home | `.hermes-evidenceops/` |
| Global config rewritten | no |

## Cloud

| Item | Value |
| --- | --- |
| `aws` CLI | absent |
| `AWS_PROFILE` / `AWS_ACCESS_KEY_ID` | unset in this shell |
| Paid resources created in M0 | none |
