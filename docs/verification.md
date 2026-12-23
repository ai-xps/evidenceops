# Verification

Recorded 23 December 2026.

| Command | Outcome |
| --- | --- |
| `uv run ruff check src tests scripts evals` | passed |
| `uv run mypy src/evidenceops` | no issues |
| `uv run pytest -q` | After fairness changes: 63 passed, 4 skipped without Postgres URL |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | After fairness changes: 67 passed with Compose Postgres |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run python scripts/restore_drill.py` | mock demo plus Postgres dump restored to `evidenceops_restore` |
| `uv run python evals/run_orchestration_compare.py` | fair mock A/B/C/D 32/32; A0 ablation 29/32 |
| `uv run python evals/run_heldout.py` | historical mock 120/120 |
| native demo, Ollama `gemma3:4b` | genuine model calls recorded |
| historical `evals/run_model_benchmark.py` four-case run | A 3/4, B/C/D 2/4; unfair A baseline |
| fair `evals/run_model_benchmark.py` 32 cases × 3 repeats | A/B/C/D all 21/96; paired ties 96/96 |
| Hermes isolated probe | only allowlisted MCP tools visible |
| Hermes demo and e2e, `gpt-oss:20b` | M0 re-ran the role demo: genuine invocation. Isolated assessor prompt returned `insufficient_evidence`. Earlier e2e C-17 `contradicted` remains a separate recorded run. |
| MLX host probe, `Qwen2.5-1.5B-Instruct-4bit` | generated `OK`; not wired into EvidenceOps |
| `uv run python scripts/check_readme.py` | passed |
| `docker compose up -d postgres && uv run alembic upgrade head` | succeeded on port 5433 |

Live HIP on `127.0.0.1:8000` and CTKG on `127.0.0.1:8001` were unreachable on 23 December 2026 during this pass. Those checks are blocked, not passed.

Skipped tests are not counted as passed.
