# Implementation status

Post-publication reconciliation: 23 December 2026. Public `main` is `a5fd8f66851902aac2c2eb1e8e0d693ce497a213`. The local checkout matched that commit and was clean at Stage 0.

Historical M0 notes that described a dirty tree ahead of `e587218` remain in [READINESS_AUDIT.md](READINESS_AUDIT.md). They are no longer the current status.

| Stage | Status | Evidence |
| --- | --- | --- |
| M0 / E0 audit | Historical snapshot preserved | [READINESS_AUDIT.md](READINESS_AUDIT.md) |
| Mock scaffold and API slice | Done | C-17 `contradicted`; credential-free demo |
| E20 review durability | Partial | Postgres restart tests exist; Compose uses Postgres checkpoints; process/CI default remains memory |
| E18 native model runtime | Partial | Genuine Ollama `gemma3:4b` calls recorded; MLX unwired; default remains mock |
| E19 Hermes isolation | Partial | Genuine local `gpt-oss:20b` invocation recorded; Nous auth still `invalid_grant` |
| E21 model benchmark | In progress | Fair native A/B/C/D all 21/96; null multi-agent gain; token totals not aggregated |
| E22 release gates | In progress | Local mock/Postgres tests pass; live HIP/CTKG and native quality remain separate |
| E23 portfolio pack | In progress | Docs must match `a5fd8f6` and later verified runs |
| M6 AWS | Not started | prepare-only; $0 spend |

Public CI run [#3](https://github.com/ai-xps/evidenceops/actions/runs/51426659365) and docs run [#3](https://github.com/ai-xps/evidenceops/actions/runs/51426659186) succeeded on `a5fd8f6`. CI uses mocks. It does not execute native-model or Hermes benchmarks and does not deploy AWS.

Stage 0 local baseline on `a5fd8f6`:

- `uv run ruff check src tests scripts evals`: passed
- `uv run mypy src/evidenceops`: 73 files, no issues
- `uv run pytest -q`: 57 passed, 3 skipped without Postgres URL
- Postgres URL set: 60 passed
- README check and mock demo: passed, C-17 `contradicted`

After fairness and durability tests:

- `uv run pytest -q`: 63 passed, 4 skipped without Postgres URL
- Postgres URL set: 67 passed
- Fair mock comparison: A/B/C/D 32/32; A0 ablation 29/32
- Fair native comparison: A/B/C/D 21/96

Fair native report recorded: A/B/C/D all 21/96. Live HIP/CTKG health checks on ports 8000/8001 were blocked in this environment.

Next action: keep E21–E23 in progress until token/citation aggregates, live adapter contracts, and remaining release gates have evidence.
