#!/usr/bin/env bash
# Local deterministic validation. Mock adapters only. No paid model calls.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

uv run ruff check src tests scripts evals
uv run mypy src/evidenceops
uv run pytest -q
uv run python scripts/check_readme.py
uv run python evals/generate_scenarios.py
uv run python evals/run_heldout.py
uv run python scripts/licence_scan.py
