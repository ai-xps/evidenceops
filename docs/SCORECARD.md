# Implementation scorecard

Filled 24 December 2026. Scores stay below 10 while production, clinical, and paid-provider gates remain closed.

| Area | Score | Note |
| --- | --- | --- |
| Scope | 9/10 | Synthetic boundary and non-goals remain documented |
| Architecture/orchestration | 9/10 | One graph; live HIP prefers `POST /retrieve`; MLX is an explicit provider with no silent fallback |
| Correctness | 8/10 | Mock C-17 `contradicted`; live C-17 with `claim_text` and `/retrieve` `contradicted`; fair native A/B/C/D still 21/96 |
| Security | 9/10 | Gateway deny, 401/404 tenancy, retrieve-answer rejection, red-team matrix, redacted `/metrics` |
| Durability | 9/10 | CI and `validate.sh` run the Postgres checkpointer path; memory remains the unit-test default |
| Test quality | 9/10 | 24 December 2026: 111 passed, 5 skipped on the unit suite; Postgres durability 6 passed; HTTP control tests added |
| Performance/cost | 8/10 | Local latency recorded; MLX probe recorded tokens; historical fair 21/96 token totals remain unaggregated; paid cost `$0` unspent |
| Operability | 9/10 | Health, redacted `/metrics` with policy-denial counters, traces, restore drill, operator loop on 8081 |
| Documentation | 9/10 | Honest mock / model / Hermes / MLX split; retrieve contract documented |
| Maintainability | 9/10 | Module tree, adapters, mypy clean |

Hard gates still open: no production deploy, no clinical validation, Nous Hermes is not logged in, native `gemma3:4b` often escalates rather than matching gold labels, the MLX SYN-042 probe escalated to human review, and memory remains the unit-test checkpointer. AWS remains prepare-only. Portfolio AWS/cloud stays 7.5/10 and production operations stays 6.5/10; see [CAPABILITY_GATES.md](CAPABILITY_GATES.md).
