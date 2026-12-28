# 10-minute portfolio review

1. Read [SAFETY.md](../SAFETY.md) and [PROJECT.md](PROJECT.md).
2. Run the mock C-17 demo: `uv run python scripts/demo.py`.
3. Confirm the outcome is `contradicted` and citations come from `northmere-acs-chest-pain`.
4. Open [architecture.md](architecture.md) and note that graph nodes never call HIP or CTKG directly.
5. Open [THREAT_TEST_MATRIX.md](THREAT_TEST_MATRIX.md), then run `uv run pytest tests/security tests/property -q` and confirm forbidden tools never execute.
6. Read [RESULTS.md](RESULTS.md) for mock, native-model, and Hermes denominators.
7. Read [limitations.md](limitations.md) and [RELEASE_GATES.md](RELEASE_GATES.md) before treating any score as a product claim.
8. Optional: inspect a native-model or Hermes command in the README. Those runs are local and opt-in.
9. Optional live check: start HIP on port 8000 and CTKG on port 8001, then run `uv run pytest -q tests/integration/test_live_c17_review.py`. That path retrieves with the C-17 claim text through HIP `/retrieve`. The published review question still abstains on live HIP `/ask`.
10. Optional operator loop: `bash scripts/run_local_loop.sh` on port `8081` with Compose Postgres. Default terminology is CTKG. If local Snowstorm is healthy, the loop also records the opt-in UK SNOMED CT pass, then reconfirms `CTKG-ACS-0010`. See [SNOMED_UK.md](SNOMED_UK.md).
11. Optional AWS prepare check: read [AWS_STAGING.md](AWS_STAGING.md) and run `terraform validate` in `infra/terraform`. No apply.

## Three local traces

These are mock traces recorded on 23 December 2026. They are teaching evidence, not clinical results.

| Trace | Request | Observed result |
| --- | --- | --- |
| Result | SYN-042 / C-17 mock demo | `completed` / `contradicted` with `northmere-acs-chest-pain` citations |
| Abstention | SYN-042 / C-19, troponin threshold claim | `completed` / `insufficient_evidence` |
| Review pause/resume | SYN-042-REVIEW / C-17 seeded verifier defect | pause `awaiting_review` / `human_review_required`, then reviewer approve resumes to `completed` / `contradicted` |

Durable restart of that review pause requires the Compose Postgres checkpointer. Memory checkpoints used by unit tests are not restart-safe. Concurrent conflicting reviewer decisions keep one stored decision; the losing request returns 409. The reviewer decision is committed before resume, so a resume crash does not erase it. `request_more_information` leaves the task awaiting owner information. These increments are on pull request [#1](https://github.com/ai-xps/evidenceops/pull/1). The previous public `main` baseline was `0f9f40b`.
