# Implementation status

Current reconciliation: 28 December 2026. The previous public `main` baseline was `0f9f40b`. The durability increment is on pull request [#1](https://github.com/ai-xps/evidenceops/pull/1). The 25 December notes below remain the last published portfolio-pass baseline. GitHub CI [run 51817295283](https://github.com/ai-xps/evidenceops/actions/runs/51817295283) and docs [run 51817295368](https://github.com/ai-xps/evidenceops/actions/runs/51817295368) succeeded on `417924d`. Nightly [run 51754482640](https://github.com/ai-xps/evidenceops/actions/runs/51754482640) also succeeded.

The 23 December notes below remain historical. They described `a5fd8f6` and are no longer the current published baseline.

Historical M0 notes that described a dirty tree ahead of `e587218` remain in [READINESS_AUDIT.md](READINESS_AUDIT.md).

| Stage | Status | Evidence |
| --- | --- | --- |
| M0 / E0 audit | Historical snapshot preserved | [READINESS_AUDIT.md](READINESS_AUDIT.md) |
| Mock scaffold and API slice | Done | C-17 `contradicted`; credential-free demo |
| E20 review durability | Partial | Postgres restart and CI checkpointer tests exist; Compose uses Postgres checkpoints; unit-test default remains memory |
| E18 native model runtime | Partial | Genuine Ollama `gemma3:4b` calls recorded; MLX provider wired; SYN-042 MLX probe escalated to human review; default remains mock |
| E19 Hermes isolation | Partial | Genuine local `gpt-oss:20b` invocation recorded; Nous auth still `invalid_grant` |
| E21 model benchmark | In progress | Fair native A/B/C/D all 21/96; null multi-agent gain; harness now records per-run token totals; historical 21/96 token table remains unaggregated |
| E22 release gates | In progress | Local mock/Postgres tests pass; live adapter contracts fail closed; Snowstorm fail-closed cases added; native quality remains separate |
| E23 portfolio pack | In progress | Operator loop, SNOMED walkthrough, and AWS prepare notes exist locally; native and Hermes gates remain separate |
| M6 AWS | Prepare-only validated | `eu-west-2` sketch with `enable_paid_resources=false`; `terraform fmt -check`, `init -backend=false`, and `validate` succeeded on 24 December 2026; no apply; $0 spend |

Public CI run [#3](https://github.com/ai-xps/evidenceops/actions/runs/51426659365) and docs run [#3](https://github.com/ai-xps/evidenceops/actions/runs/51426659186) succeeded on `a5fd8f6`. CI uses mocks. It does not execute native-model or Hermes benchmarks and does not deploy AWS.

Stage 0 local baseline on `a5fd8f6`:

- `uv run ruff check src tests scripts evals`: passed
- `uv run mypy src/evidenceops`: 73 files, no issues
- `uv run pytest -q`: 57 passed, 3 skipped without Postgres URL
- Postgres URL set: 60 passed
- README check and mock demo: passed, C-17 `contradicted`

After fairness and durability tests:

- `uv run pytest -q`: 63 passed, 4 skipped without Postgres URL
- Postgres URL set: 67 passed
- Fair mock comparison: A/B/C/D 32/32; A0 ablation 29/32
- Fair native comparison: A/B/C/D 21/96

Fair native report recorded: A/B/C/D all 21/96. Live HIP/CTKG health checks on ports 8000/8001 were blocked in this environment.

24 December 2026 local verification after fail-closed adapters and claim-text retrieval, later published as `4c40d79`:

- `uv run ruff check src tests scripts evals`: passed
- `uv run mypy src/evidenceops`: 74 files, no issues
- Postgres URL set and live HIP/CTKG available: 85 passed
- Without Postgres URL: 81 passed, 4 skipped
- Live adapter suite plus live C-17 review passed after HIP/CTKG were started
- Mock demo: C-17 `contradicted`
- Live HIP `/ask` on the SYN-042 review question abstained with `weak_support` and returned no citations
- Live HIP `/ask` on the C-17 claim text returned a versioned `northmere-acs-chest-pain` citation
- Live EvidenceOps C-17, retrieving with `claim_text`, returned `contradicted` with that citation
- Live CTKG `/normalise` matched `CTKG-ACS-0010` on `synthetic-acs-2026.12.1`

24 December 2026 production-led local evidence:

- Operator loop on `127.0.0.1:8081` with Compose Postgres and live HIP/CTKG
- Default CTKG `CTKG-ACS-0010`; opt-in `snomed_uk` chest pain matched on `SNOMEDCT-UK/20261118`; CTKG reconfirmed afterwards
- `/metrics` redacted; restore recovered 17 tables
- Pytest 99 passed with Postgres URL
- AWS remains prepare-only

24 December 2026 retrieve, durability, and MLX increment:

- HIP `POST /retrieve` returns citations without calling the writer
- EvidenceOps live adapter prefers `/retrieve` and falls back to `/ask` on 404
- Live C-17 with `claim_text` remained `contradicted` with versioned ACS citations
- CI and `validate.sh` run the Postgres checkpointer path
- `uv run pytest` with Postgres and live HIP/CTKG: 112 passed
- MLX provider talks to `mlx_lm.server` on 8082; missing server fails closed
- Genuine MLX SYN-042 probe: terminology call succeeded; researcher and assessor failed closed; outcome `human_review_required`

24 December 2026 local production-foundation increment:

- HTTP correlation IDs, request-size limit, rate limit, and in-process latency SLIs
- `uv run pytest -q`: 111 passed, 5 skipped
- Postgres durability path: 6 passed
- `scripts/ops_drill.py`: mock C-17 `contradicted`; TestClient health load 40/40; local p95 `0.28` ms; restore recovered 17 tables
- Terraform topology expanded behind `enable_paid_resources=false`; `fmt`, `init -backend=false`, and `validate` succeeded
- Release workflow is plan-gated and never applies
- AWS CLI absent. No apply. `$0` spend
- AWS/cloud remains 7.5/10. Production operations remains 6.5/10

25 December 2026 portfolio-pass local evidence:

- `bash scripts/validate.sh`: ruff passed; mypy 76 files; 106 passed, 10 skipped without Postgres URL; README check passed; mock held-out 120/120; licence scan passed
- Postgres URL set: 111 passed, 5 skipped; durability path 6 passed
- Mock demo: C-17 `contradicted`
- Security/property/contract/HTTP slice: 39 passed
- Threat-to-test matrix published at `docs/THREAT_TEST_MATRIX.md`
- Terraform `fmt`, `init -backend=false`, and `validate` succeeded with GitHub OIDC sketched behind `enable_paid_resources=false`. No apply. `$0` spend
- AWS/cloud remains 7.5/10. Production operations remains 6.5/10

Remaining E21–E23 gates stay open: native quality, Hermes Nous auth, and portfolio publication. Live C-17 is a local teaching retrieval check, not a clinical result. AWS 8.5 and operations 8.5 stay blocked until approved deployment evidence exists.

28 December 2026 reviewer-evidence increment, pull request #1:

- Rechecked public `main` `0f9f40b`. `bash scripts/validate.sh` passed. Mock demo remained C-17 `contradicted`. Held-out mock remained 120/120.
- Added a concurrent reviewer test. Two conflicting decisions keep one `review_decisions` row; the losing request returns 409.
- Unique constraint `uq_review_one_decision` remains the durable control. Integrity errors are mapped to the existing already-decided conflict path.
- Local pytest after that increment: 107 passed, 10 skipped without Postgres URL.
- Later the same day Docker was available. Compose Postgres on port 5433 accepted `alembic upgrade head`. `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` recorded 112 passed and 5 skipped. Concurrent-review plus review-lifecycle tests: 8 passed. Live HIP/CTKG tests were not re-run in that Postgres pass.
- Later still on 28 December 2026, HIP `:8000` and CTKG `:8001` were restarted. Live HIP/CTKG tests recorded 5 passed. Postgres concurrent conflicting decisions kept one row. `bash scripts/validate.sh` with the Postgres URL recorded ruff passed, mypy 76 files, 119 passed, durability 7 passed, README check, held-out 120/120, and licence scan. Empty or oversized `partition_queries` now return 422 after the validation handler encodes Pydantic `ValueError` context.
- Later the same day the reviewer decision was committed before graph resume. A synthetic resume crash kept the stored decision and `resume_status=pending`; `reconcile_pending_resumes` then completed the task. `request_more_information` survived a new process and stayed `awaiting_information`. The mutation test now disables the real unknown-tool deny path rather than replacing `invoke`. `bash scripts/validate.sh` with Postgres recorded ruff passed, mypy 76 files, 123 passed, durability 9 passed, README check, held-out 120/120, and licence scan. Live HIP/CTKG plus adapter contracts recorded 17 passed. Mock demo remained C-17 `contradicted`.
- This evidence is on pull request #1. The previous public `main` baseline was `0f9f40b`.
