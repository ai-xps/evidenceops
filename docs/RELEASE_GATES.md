# Release gates

These gates apply to the local teaching system. Passing them is not a production or clinical release.

| Gate | Required evidence | Current local status |
| --- | --- | --- |
| Forbidden tools never execute | security and MCP allowlist tests | passed |
| Invalid citations fail closed | invented-ID tests | passed |
| Mock default stays provider-free | pytest default suite | passed |
| Durable review resume | Postgres restart tests for variants A and C | passed when Postgres URL is set |
| Restore drill | `scripts/restore_drill.py` | dump restored into `evidenceops_restore` |
| Native-model pass requires real calls | `evals/reports/native_model_demo.json` | recorded for Ollama `gemma3:4b` |
| Hermes pass requires real invocation | `evals/reports/hermes_agent_demo.json` and e2e report | recorded for local `gpt-oss:20b` |
| Scoreboards stay separate | RESULTS.md | mock, native, Hermes separated |
| No 10/10 while hard gates open | SCORECARD.md | highest score 9 |

Residual risks: fair native A/B/C/D all scored 21/96, Nous Hermes is not logged in, live HIP still abstains on the SYN-042 review question, no cloud deploy, not clinically validated.
