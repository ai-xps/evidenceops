#!/usr/bin/env bash
# Fail if obvious API-key patterns appear in the tree. Empty assignments are ignored.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

assignment='OPENAI_API_KEY='
pattern="sk-[A-Za-z0-9]{20,}|${assignment}.+[A-Za-z0-9]"
sample_sk="sk-$(printf 'a%.0s' {1..20})"
sample_assignment="${assignment}not-a-real-key"

if ! printf '%s\n' "$sample_sk" | grep -E "$pattern" >/dev/null; then
  echo "Secret scan failed its sk- control"
  exit 1
fi
if ! printf '%s\n' "$sample_assignment" | grep -E "$pattern" >/dev/null; then
  echo "Secret scan failed its assignment control"
  exit 1
fi
if grep -RInE "$pattern" --exclude-dir=.git --exclude-dir=.venv --exclude-dir=.mypy_cache --exclude-dir=.ruff_cache --exclude-dir=.pytest_cache .; then
  echo "Possible secret detected"
  exit 1
fi
echo "No obvious API key patterns found"
