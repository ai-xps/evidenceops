# Implementation scorecard

Filled 23 December 2026. Scores stay below 10 while production, clinical, and paid-provider gates remain closed.

| Area | Score | Note |
| --- | --- | --- |
| Scope | 9/10 | Synthetic boundary and non-goals remain documented |
| Architecture/orchestration | 8/10 | One graph; native and Hermes workers stay adapters |
| Correctness | 7/10 | Mock C-17 contradicted; fair native A/B/C/D all scored 21/96 with no multi-agent gain |
| Security | 8/10 | Gateway deny, 401/404 tenancy, Hermes MCP allowlist verified |
| Durability | 7/10 | Postgres restart tests passed; memory remains the default checkpointer |
| Test quality | 8/10 | 24 December 2026: fail-closed adapter contracts and live C-17 retrieval added; 85 passed with Postgres and live HIP/CTKG. Historical 67-pass Postgres total remains the 23 December baseline. |
| Performance/cost | 7/10 | Local latency recorded; paid cost remains unknown/unspent |
| Operability | 8/10 | Health, traces, restore drill, separate scoreboards |
| Documentation | 8/10 | Honest mock / model / Hermes split |
| Maintainability | 8/10 | Module tree, adapters, mypy clean |

Hard gates still open: no production deploy, no clinical validation, Nous Hermes is not logged in, native `gemma3:4b` often escalates rather than matching gold labels, MLX is unwired, and durable review is not the process default. AWS remains prepare-only.
