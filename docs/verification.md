# Verification

Recorded 23 December 2026. A 24 December 2026 re-run is appended below; earlier rows stay as historical evidence.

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

## 24 December 2026

| Command | Outcome |
| --- | --- |
| `uv run ruff check src tests scripts evals` | passed |
| `uv run mypy src/evidenceops` | no issues in 74 files |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 85 passed with Postgres and live HIP/CTKG available; without Postgres URL, 81 passed and 4 skipped |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run pytest -q tests/integration/test_live_hip_ctkg.py tests/integration/test_live_c17_review.py` | passed after HIP `:8000` and CTKG `:8001` were started |
| live HIP `/ask` with SYN-042 review question | abstained, `weak_support`, 0 citations |
| live HIP `/ask` with C-17 claim text | answered, citation `northmere-acs-chest-pain` version `1` |
| live EvidenceOps C-17 with `claim_text` retrieval | `contradicted`, citation `northmere-acs-chest-pain` version `1` |
| live CTKG `/normalise` `chest pain` | matched `CTKG-ACS-0010`, release `synthetic-acs-2026.12.1` |

Skipped tests are not counted as passed.
