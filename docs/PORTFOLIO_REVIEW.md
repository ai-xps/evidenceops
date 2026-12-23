# 10-minute portfolio review

1. Read [SAFETY.md](../SAFETY.md) and [PROJECT.md](PROJECT.md).
2. Run the mock C-17 demo: `uv run python scripts/demo.py`.
3. Confirm the outcome is `contradicted` and citations come from `northmere-acs-chest-pain`.
4. Open [architecture.md](architecture.md) and note that graph nodes never call HIP or CTKG directly.
5. Run `uv run pytest tests/security tests/property -q` and confirm forbidden tools never execute.
6. Read [RESULTS.md](RESULTS.md) for development versus held-out denominators.
7. Read [limitations.md](limitations.md) before treating any score as a product claim.
