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
| `uv run mypy src/evidenceops` | no issues in 75 files |
| `bash scripts/validate.sh` | ruff passed; mypy 75 files; 86 passed and 4 skipped without Postgres URL; README check passed; mock held-out 120/120 |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 85 passed with Postgres and live HIP/CTKG available; without Postgres URL, 81 passed and 4 skipped |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run pytest -q tests/integration/test_live_hip_ctkg.py tests/integration/test_live_c17_review.py` | passed after HIP `:8000` and CTKG `:8001` were started |
| live HIP `/ask` with SYN-042 review question | abstained, `weak_support`, 0 citations |
| live HIP `/ask` with C-17 claim text | answered, citation `northmere-acs-chest-pain` version `1` |
| live EvidenceOps C-17 with `claim_text` retrieval | `contradicted`, citation `northmere-acs-chest-pain` version `1` |
| live CTKG `/normalise` `chest pain` | matched `CTKG-ACS-0010`, release `synthetic-acs-2026.12.1` |
| local Snowstorm UK RF2 load | International `20260801` on `MAIN`; UK Edition, Clinical content, and Clinical Refsets on `MAIN/SNOMEDCT-UK` |
| `snomed_uk` adapter `chest pain` | matched on `http://snomed.info/sct`, release `SNOMEDCT-UK/20261118`, candidates `[]` |
| `snomed_uk` unknown surface | abstained `unknown_span`, candidates `[]` |
| CQ03-equivalent ECL on loaded UK release | chest pain is not a descendant of ACS; ACS descendant total is 1, so STEMI/NSTEMI/unstable angina are not under ACS on this release |
| default CTKG after SNOMED load | still `CTKG-ACS-0010` |
| restore drill | host `pg_dump` restored 17 tables |
| Terraform `fmt -check`, `init -backend=false`, `validate` | succeeded; no apply |

## 24 December 2026 production-led upgrade

| Command | Outcome |
| --- | --- |
| preflight HIP/CTKG/Snowstorm | health 200; Snowstorm `UP`; public RF2 filename scan clean |
| `bash scripts/validate.sh` | ruff passed; mypy 75 files; 95 passed and 4 skipped without Postgres URL; README check passed; mock held-out 120/120; licence scan passed |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 99 passed |
| live HIP/CTKG tests | 5 passed |
| `bash scripts/run_local_loop.sh` | C-17 `contradicted`, CTKG `CTKG-ACS-0010`, C-19 `insufficient_evidence`, review resume, restore 17 tables, `snomed_uk` chest pain matched on `SNOMEDCT-UK/20261118` with candidates `[]`, unknown span and unmatched key abstained, CTKG reconfirmed |
| `/health/ready` and `/metrics` | CTKG ready; metrics redacted |
| Terraform `fmt -check`, `init -backend=false`, `validate` | succeeded with `enable_paid_resources=false`; no apply |
| 07 `evidenceops_http` run `ae3408587334` | 16/16 applicable, 21 unsupported; historical scoreboards unchanged |

## 24 December 2026 retrieve, durability, and MLX increment

| Command | Outcome |
| --- | --- |
| `uv run ruff check src tests scripts evals` | passed |
| `uv run mypy src/evidenceops` | no issues in 75 files |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 112 passed with Postgres and live HIP/CTKG |
| `bash scripts/validate.sh` with Postgres URL | ruff, mypy, 112 passed, Postgres checkpointer 6 passed, README check, mock held-out 120/120, licence scan |
| live HIP `POST /retrieve` with C-17 claim text | `retrieved`; ACS passage present; writer not called |
| live HIP `POST /ask` with SYN-042 review question | abstained, `weak_support`, 0 citations |
| live EvidenceOps C-17 with `claim_text` retrieval | `contradicted`; adapter route `retrieve` |
| MLX `mlx_lm.server` on `127.0.0.1:8082` | short completion `OK`; usage recorded |
| EvidenceOps MLX SYN-042 probe | genuine `mlx` calls; terminology `ok`; researcher and assessor failed closed; `human_review_required` |
| 07 `evidenceops_http` run `10f905e0437d` | 21/21 applicable, 21 unsupported; historical scoreboards unchanged |

## 25 December 2026

| Command | Outcome |
| --- | --- |
| `bash scripts/validate.sh` | ruff passed; mypy 76 files; 106 passed, 10 skipped without Postgres URL; README check passed; mock held-out 120/120; licence scan passed |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 111 passed, 5 skipped |
| Postgres durability path | 6 passed |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run pytest tests/security tests/property tests/contract/test_live_adapter_contracts.py tests/unit/test_http_controls.py -q` | 39 passed |
| Terraform `fmt -check`, `init -backend=false`, `validate` | succeeded with `enable_paid_resources=false`; OIDC resources remain count 0; no apply |

Skipped tests are not counted as passed. Licensed RF2 and the local ACS map stay outside this repository. E11/E21-E23 remain open. The Ollama `native_model_demo.json` record was preserved.

## 28 December 2026

| Command | Outcome |
| --- | --- |
| `bash scripts/validate.sh` | passed earlier the same day; mock demo remained C-17 `contradicted` |
| `uv run pytest -q tests/e2e/test_concurrent_review.py tests/e2e/test_review_lifecycle.py` | 8 passed |
| `docker compose up -d postgres && uv run alembic upgrade head` | succeeded on port 5433 |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q` | 112 passed, 5 skipped |
| live HIP/CTKG tests | not re-run in this Postgres pass |
| later live HIP/CTKG re-run after services restarted | 5 passed |
| `EVIDENCEOPS_TEST_POSTGRES_URL=... uv run pytest -q tests/integration/test_postgres_concurrent_review.py` | 1 passed |
| `bash scripts/validate.sh` with Postgres URL | ruff passed; mypy 76 files; 119 passed; durability 7 passed; held-out 120/120 |
| empty `partition_queries` | 422 after validation errors became JSON-serialisable |
| later `bash scripts/validate.sh` with Postgres URL | ruff passed; mypy 76 files; 123 passed; durability 9 passed; held-out 120/120 |
| live HIP/CTKG plus adapter contracts | 17 passed |
| `uv run python scripts/demo.py` | C-17 `contradicted` |

The concurrent-review increment, partition-query 422 fix, resume-durability commit, recovery tests, and mutation test are on pull request [#1](https://github.com/ai-xps/evidenceops/pull/1). The previous public `main` baseline was `0f9f40b`. AWS remains prepare-only.
