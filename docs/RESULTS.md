# Results

Recorded 23 December 2026, with a 24 December 2026 adapter-contract addendum. These are not clinical results.

Current published code baseline: fail-closed adapter increment `4c40d79`, with later documentation reconciliation on `main`. Historical mock, native-model and Hermes runs below keep their original conditions. A later fair comparison, if recorded, supersedes the four-case native table for orchestration ranking only.

## 24 December 2026 addendum

Local re-run on `3c0eba6`, later published as `4c40d79`, with fail-closed adapters and claim-text retrieval:

- Mock held-out: 120/120. Historical 23 December report remains in git history.
- Live HIP/CTKG contract tests passed after the local services were started.
- Live HIP abstained on the SYN-042 review question and returned citations for the C-17 claim text.
- Live EvidenceOps C-17, retrieving with `claim_text`, returned `contradicted` with a versioned `northmere-acs-chest-pain` citation.
- This addendum is not a native-model or Hermes score.

## Scoreboards

| Scoreboard | Mode | What it measures |
| --- | --- | --- |
| `evidenceops_offline` | mock | Deterministic policy, routing, and contract behaviour |
| `evidenceops_model` | native_model | Genuine local Ollama calls |
| `hermes_agent` | hermes | Genuine isolated Hermes calls |

A fake-provider test is contract evidence only.

## Mock slice

- SYN-042 / C-17 outcome: `contradicted`
- Citations: fictional `northmere-acs-chest-pain` passages
- Terminology: `CTKG-ACS-0010`
- HIP generated answer: ignored

## Tests

Stage 0 re-run on 23 December 2026 against clean public `main` `a5fd8f6`:

- `uv run pytest -q`: 57 passed, 3 skipped. The skipped tests need `EVIDENCEOPS_TEST_POSTGRES_URL`.
- `EVIDENCEOPS_TEST_POSTGRES_URL=postgresql+psycopg://evidenceops:evidenceops@localhost:5433/evidenceops uv run pytest -q`: 60 passed
- `uv run ruff check src tests scripts evals`: passed
- `uv run mypy src/evidenceops`: no issues

After the fairness and durability test additions:

- `uv run pytest -q`: 63 passed, 4 skipped without Postgres URL
- Postgres URL set: 67 passed

The earlier M0 dirty-tree run recorded the Stage 0 counts. Skipped tests are not passes.

## Development comparison

Scoreboard: `evidenceops_offline`. Split: development. Mode: mock.

Historical mock comparison, recorded while A skipped the verifier, was A 29/32 and B/C/D 32/32. Those figures are not a fair quality ranking.

Fair mock rerun on 23 December 2026, after primary A kept verifier and review gates:

| Variant | Passed | Denominator |
| --- | --- | --- |
| A | 32 | 32 |
| B | 32 | 32 |
| C | 32 | 32 |
| D | 32 | 32 |

A0 no-verifier ablation remained 29/32. Mock equality is not a native-model quality claim.

## Held-out

Scoreboard: `evidenceops_offline`. Split: held-out. Mode: mock.

**120/120** held-out scenarios passed in mock mode. Held-out data was not used to tune native-model or Hermes prompts.

## Native model

Scoreboard: `evidenceops_model`. Provider: Ollama. Model: `gemma3:4b`.

One genuine SYN-042 run invoked terminology, researcher, assessor, and verifier with recorded request IDs. The task escalated to human review. That is an honest model outcome, not a quality claim.

Frozen paired subset, one repeat, protocol in `evals/PROTOCOL_MODEL.md`:

| Variant | Passed | Denominator |
| --- | --- | --- |
| A | 3 | 4 |
| B | 2 | 4 |
| C | 2 | 4 |
| D | 2 | 4 |

On this four-case local run, variant A scored 3/4 and B/C/D scored 2/4. That table is historical and unfair: A then skipped terminology, the assessor node, and the verifier, so it could not take the review path required by `DEV-027`. Do not use it as a primary ranking.

Fair native rerun, 23 December 2026. Protocol: `evals/PROTOCOL_MODEL.md`. Cohort SHA-256 `65afc7bc4f9d8d277312a7aedd6a253683ecffeaa62f4c0839f0f58d36051b9e`. 32 development graph cases, 3 repeats, Ollama `gemma3:4b`. Held-out unused. Report: `evals/reports/model_orchestration_compare_fair.md`.

| Variant | Passed | Denominator | P50 ms | P95 ms |
| --- | --- | --- | --- | --- |
| A | 21 | 96 | 5565 | 9607 |
| B | 21 | 96 | 5688 | 7045 |
| C | 21 | 96 | 6112 | 14760 |
| D | 21 | 96 | 5745 | 11973 |

Each variant scored 7/32 on every repeat. Paired comparison versus A: 96 ties, 0 wins, 0 losses for B, C and D.

Passing cases were the same for every variant: C-18 `supported` (`DEV-019`), simple lookups (`DEV-021`, `DEV-023`, `DEV-039`), and the three review cases (`DEV-025`–`DEV-027`). Primary A reached `awaiting_review` on `DEV-027`. The remaining 25 cases per repeat escalated to `human_review_required`, including gold-label `contradicted` and `insufficient_evidence` claims.

This is a null result. No multi-agent quality gain was measured. Prefer A unless a later measured gain justifies extra latency, tokens and maintenance. Token and cost totals were not aggregated in this historical run; cost remains `unknown`. Later harness code records per-run token totals. This is not a clinical result.

## MLX probe

Scoreboard: `evidenceops_model`. Provider: `mlx`. Model: `mlx-community/Qwen2.5-1.5B-Instruct-4bit` through `mlx_lm.server` on `127.0.0.1:8082`.

On 24 December 2026 a genuine SYN-042 run made four recorded MLX calls. Terminology succeeded. The researcher and assessor calls failed closed. The task escalated to `human_review_required`. This is wiring evidence, not a quality score and not comparable to the Ollama `gemma3:4b` 21/96 table.

## Hermes

Scoreboard: `hermes_agent`. Hermes commit `0e87c0a41b6d`. Isolated worker tools: `mcp_evidenceops_search_evidence`, `mcp_evidenceops_resolve_terminology`.

Global Hermes config remains Nous. On this later pass, `hermes status` reported Nous Portal not logged in and no access token. The dedicated worker previously used local custom Ollama `gpt-oss:20b`. `gemma3:4b` does not support Hermes tools. `qwen3:8b` is below the Hermes 64K context minimum.

Genuine evidence:

- Role demo produced a schema-shaped claim assessment from `gpt-oss:20b`
- Researcher called the allowlisted MCP search tool
- End-to-end SYN-042 / C-17 completed as `contradicted` with four Hermes role calls and three citations

This is a genuine invocation record, not a Hermes quality score and not comparable to the native `gemma3:4b` paired subset.
