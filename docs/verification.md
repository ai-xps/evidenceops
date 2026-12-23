# Verification

Recorded 23 December 2026.

| Command | Outcome |
| --- | --- |
| `uv run ruff check src tests scripts evals` | passed |
| `uv run mypy src/evidenceops` | no issues |
| `uv run pytest -q` | 31 passed, 1 skipped without Postgres URL |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 32 passed with Compose Postgres |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run python evals/run_orchestration_compare.py` | A 29/32, B/C/D 32/32 |
| `uv run python evals/run_heldout.py` | 120/120 |
| `terraform -chdir=infra/terraform validate` | valid |
| `uv run python scripts/check_readme.py` | passed |
| `docker compose up -d postgres && uv run alembic upgrade head` | succeeded on port 5433 |

Postgres integration test skipped unless `EVIDENCEOPS_TEST_POSTGRES_URL` is set.
