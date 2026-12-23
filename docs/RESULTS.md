# Results

Recorded 23 December 2026. These are not clinical results.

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

M0 re-run on 23 December 2026 against the dirty local tree:

- `uv run pytest -q`: 57 passed, 3 skipped. The skipped tests need `EVIDENCEOPS_TEST_POSTGRES_URL`.
- `EVIDENCEOPS_TEST_POSTGRES_URL=postgresql+psycopg://evidenceops:evidenceops@localhost:5433/evidenceops uv run pytest -q`: 60 passed
- `uv run ruff check src tests scripts evals`: passed
- `uv run mypy src/evidenceops`: no issues

## Development comparison

Scoreboard: `evidenceops_offline`. Split: development. Mode: mock.

Historical mock comparison remains the offline baseline. Earlier recorded figures were A 29/32 and B/C/D 32/32. Those figures do not show a model-backed multi-agent advantage.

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

On this four-case local run, variant A scored 3/4 and B/C/D scored 2/4. That is not yet a fair quality comparison: A skips terminology, the assessor node, and the verifier, so it cannot take the review path required by `DEV-027`. B/C/D more often escalated gold-label `contradicted` claims to human review. The sample is too small to declare an optimised default.

## Hermes

Scoreboard: `hermes_agent`. Hermes commit `0e87c0a41b6d`. Isolated worker tools: `mcp_evidenceops_search_evidence`, `mcp_evidenceops_resolve_terminology`.

Global Hermes config remains Nous. Nous auth currently reports `invalid_grant` and `relogin_required`, so the dedicated worker used local custom Ollama `gpt-oss:20b`. `gemma3:4b` does not support Hermes tools. `qwen3:8b` is below the Hermes 64K context minimum.

Genuine evidence:

- Role demo produced a schema-shaped claim assessment from `gpt-oss:20b`
- Researcher called the allowlisted MCP search tool
- End-to-end SYN-042 / C-17 completed as `contradicted` with four Hermes role calls and three citations

This is a genuine invocation record, not a Hermes quality score and not comparable to the native `gemma3:4b` paired subset.
