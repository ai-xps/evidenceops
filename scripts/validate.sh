#!/usr/bin/env bash
# Local deterministic validation. Mock adapters only. No paid model calls.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

uv run ruff check src tests scripts evals
uv run mypy src/evidenceops
uv run pytest -q
if [ -n "${EVIDENCEOPS_TEST_POSTGRES_URL:-}" ]; then
  EVIDENCEOPS_CHECKPOINTER=postgres uv run pytest -q \
    tests/integration/test_postgres_review_restart.py \
    tests/integration/test_postgres_concurrent_review.py \
    tests/integration/test_postgres_review_recovery.py \
    tests/integration/test_postgres_checkpointer_ci.py \
    tests/integration/test_persistence.py
fi
uv run python scripts/check_readme.py
uv run python evals/generate_scenarios.py
uv run python evals/run_heldout.py
uv run python scripts/licence_scan.py
