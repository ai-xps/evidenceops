# Release gates

These gates apply to the local teaching system. Passing them is not a production or clinical release.

| Gate | Required evidence | Current local status |
| --- | --- | --- |
| Forbidden tools never execute | security and MCP allowlist tests | passed |
| Invalid citations fail closed | invented-ID tests | passed |
| Mock default stays provider-free | pytest default suite | passed |
| Durable review resume | Postgres restart tests for variants A and C | passed when Postgres URL is set |
| Restore drill | `scripts/restore_drill.py` | dump restored into `evidenceops_restore` |
| Forged HIP provenance fails closed | `tests/security/test_e22_gaps.py` | empty source or version is malformed |
| Reviewer impersonation denied | `tests/security/test_e22_gaps.py` | analyst decision returns 403 |
| Crash after review decision then resume | `tests/integration/test_postgres_review_restart.py` and `tests/integration/test_postgres_review_recovery.py` | decision survives a resume crash; pending resume recovers |
| Concurrent conflicting decisions | `tests/integration/test_postgres_concurrent_review.py` | one stored decision; loser returns 409 |
| Unknown-tool deny mutation | `tests/security/test_mutation_controls.py` | removing the deny control makes the safety assertion fail |
| Snowstorm fail-closed | `tests/unit/test_snowstorm_adapter.py` and `tests/security/test_e22_gaps.py` | missing map/release, unknown span, Snowstorm down; no CTKG fallback |
| Native-model pass requires real calls | `evals/reports/native_model_demo.json` | recorded for Ollama `gemma3:4b` |
| Hermes pass requires real invocation | `evals/reports/hermes_agent_demo.json` and e2e report | recorded for local `gpt-oss:20b` |
| Scoreboards stay separate | RESULTS.md | mock, native, Hermes separated |
| No 10/10 while hard gates open | SCORECARD.md | highest score 9 |

Residual risks: fair native A/B/C/D all scored 21/96, Nous Hermes is not logged in, live HIP `/ask` still abstains on the SYN-042 review question, the MLX SYN-042 probe escalated to human review, no cloud deploy, not clinically validated.
