# Implementation scorecard

Filled 23 December 2026. Scores stay below 10 while production, clinical, and paid-provider gates remain closed.

| Area | Score | Note |
| --- | --- | --- |
| Scope | 9/10 | Synthetic boundary and non-goals remain documented |
| Architecture/orchestration | 8/10 | One graph; native and Hermes workers stay adapters |
| Correctness | 7/10 | Mock C-17 contradicted; native A vs C is not yet a fair comparison |
| Security | 8/10 | Gateway deny, 401/404 tenancy, Hermes MCP allowlist verified |
| Durability | 7/10 | Postgres restart tests passed; memory remains the default checkpointer |
| Test quality | 8/10 | M0: 57 passed / 3 skipped without Postgres URL; 60 passed with Postgres |
| Performance/cost | 7/10 | Local latency recorded; paid cost remains unknown/unspent |
| Operability | 8/10 | Health, traces, restore drill, separate scoreboards |
| Documentation | 8/10 | Honest mock / model / Hermes split |
| Maintainability | 8/10 | Module tree, adapters, mypy clean |

Hard gates still open: no production deploy, no clinical validation, Nous Hermes auth requires relogin, native paired sample is four cases with one repeat, variant A is not a comparable single-agent baseline, MLX is unwired, and durable review is not the default. AWS remains prepare-only.
