# Readiness audit — AI-XPS EvidenceOps

## 24 December 2026 portfolio audit

Local `main` matched `origin/main` at `3c0eba62580f3652750c1bcf571dadeb70ededa9`. Two untracked historical native reports were left untouched. The working tree was otherwise clean before this session's adapter and CI changes.

See [PORTFOLIO_READINESS_AUDIT.md](PORTFOLIO_READINESS_AUDIT.md) for the five-repository matrix. The sections below remain historical.

## Post-publication reconciliation

Public `main` is now `a5fd8f66851902aac2c2eb1e8e0d693ce497a213`, published as “Publish local model, Hermes, durable review, and M0 audit evidence.” GitHub CI run [#3](https://github.com/ai-xps/evidenceops/actions/runs/51426659365) succeeded. The M0 sections below remain the dated dirty-tree snapshot taken before that publication. They are historical provenance, not the current checkout state.

Stage 0 on 23 December 2026 found local `main` clean and identical to `origin/main` at `a5fd8f6`. Subsequent local work added a fair primary A baseline and a pre-registered expanded native protocol. The M0 four-case native table below remains historical and unfair.

On this later pass, `hermes status` reported Nous Portal not logged in and no access token. That is still unauthenticated. Live HIP `127.0.0.1:8000` and CTKG `127.0.0.1:8001` were unreachable.

## M0 dirty-tree snapshot

M0 re-audit date: 23 December 2026. This section records the local checkout at M0, not the later public `main` snapshot and not the original empty-workspace E0 notes.

No application source was changed during this M0 pass. Secrets and tokens were not printed. No AWS resource was created. No paid model call was made.

EvidenceOps is a synthetic teaching and portfolio system. It is not clinically validated and is not for patient care.

## 0. Why this re-audit exists

The Notion completion addendum inspected public `ai-xps/evidenceops` `main` and described a mock-only tree: no model adapter, Hermes always blocked, memory checkpoints, hard-coded `offline_mock`.

That description is true of committed `origin/main` at `e587218ae18c9a1752f5a9862574c53a90f80643`. It is **not** true of this local working tree. Local uncommitted work already adds native-model and Hermes adapters, review durability, and separate scoreboards. M0 therefore audits the dirty checkout and records the discrepancy.

Uncommitted local work was preserved. Nothing was reset, cleaned, or committed.

## 1. Target workspace

| Item | Observation |
| --- | --- |
| Path | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/09-evidenceops` |
| Git | Repository on `main`, tracking `origin/main` |
| Remote | `https://github.com/ai-xps/evidenceops.git` |
| HEAD | `e587218ae18c9a1752f5a9862574c53a90f80643` — `Fix clean-checkout evaluation imports used by CI.` |
| Working tree | Dirty. Substantial uncommitted implementation and docs. |
| Public CI on HEAD | Latest `ci` run succeeded: test, terraform, readme |

## 2. Repository inventory

| Component | Path | Remote | Branch | HEAD | Working tree |
| --- | --- | --- | --- | --- | --- |
| EvidenceOps | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/09-evidenceops` | `https://github.com/ai-xps/evidenceops.git` | `main` | `e587218ae18c9a1752f5a9862574c53a90f80643` | dirty |
| Healthcare Intelligence Platform | `/Users/ante/Documents/Projects/Learning/healthcare_intel_platform` | `https://github.com/ai-xps/healthcare-intel-platform.git` | `govern-bounded-workflow` | `71d8cbc1fb946c3d2debe3e53101165af0b62093` | clean |
| Clinical Terminology KG | `/Users/ante/Documents/Projects/Learning/clinical_term_KG` | `https://github.com/ai-xps/clinical-term-kg.git` | `main` | `04096f92f00d250c00c2dffc17e05f12f487173c` | clean |
| Claim-support lab | `/Users/ante/Documents/Projects/Learning/llmeval_humanagreement` | `https://github.com/ai-xps/claim-support-lab.git` | `main` | `7abe2d2e8bd07097d8eec73dcf0dae272ce77b88` | dirty: 1 path |
| Agent Reliability Benchmark | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/07-agent-reliability-benchmark` | `https://github.com/ai-xps/agent-reliability-benchmark.git` | `main` | `fa718f8dbe63cd004482046595a71febde654420` | clean |
| LLM inference benchmark | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/08-llm-inference-benchmark` | `https://github.com/ai-xps/llm-inference-benchmark.git` | `main` | `49e71f7cf9bdc840e64900828e952a888aa7d6a7` | dirty |
| Hermes Agent | `/Users/ante/.hermes/hermes-agent` | `https://github.com/NousResearch/hermes-agent.git` | `main` | `0e87c0a41b6d468c541a0932c6465e0f8b209c23` | untracked `.install_method` only |

HIP, CTKG, claim-support lab, Hermes, and the reliability benchmark were not modified.

## 3. Local environment

Recorded in [ENVIRONMENT.md](ENVIRONMENT.md).

| Item | Observation |
| --- | --- |
| Host | Apple M5 Max, arm64 |
| EvidenceOps Python | 3.12 via project `.venv` |
| Shell `python3` | 3.12.13 |
| `uv` | 0.11.21 |
| Docker / Compose | 29.5.3 / v5.1.4 |
| Postgres | Compose service healthy on host port 5433 |
| Disk | about 896 GiB free on the data volume |
| AWS CLI | absent |
| AWS keys / profile in this shell | unset |
| `.env` | absent; defaults come from code and optional env |

## 4. Capability status — current local tree

| Capability | Status | Evidence |
| --- | --- | --- |
| Mock vertical slice | Implemented | `scripts/demo.py` returned SYN-042 / C-17 `contradicted` |
| Policy gateway | Implemented | deny-by-default tools; graph nodes call `tools/gateway.py` |
| HIP / CTKG | Mock default; live HTTP adapters exist | default `EVIDENCEOPS_INTEGRATION_MODE=mock` |
| Claim assessment default | Implemented | `ReferenceClaimAssessor` in `offline_mock` |
| Native model runtime | Partial, opt-in | `src/evidenceops/models/`; factory supports `fake`, `ollama`, `openai_compat` |
| MLX provider | Unavailable in EvidenceOps | MLX works on the host Python; not installed in the EvidenceOps venv; no `mlx` provider |
| Hermes worker | Partial | isolated subprocess; genuine local Ollama run possible; Nous auth blocked |
| Human review API | Implemented | approve / decline / request-more-information |
| Durable checkpoints | Partial | Postgres saver exists and is tested; process default remains `memory` |
| A–D comparison | Partial | mock historical reports plus a 4-case native subset |
| AWS / Terraform | Prepare-only | `infra/terraform`; no apply |

## 5. Tests and CI baseline — this M0 run

Commands executed on 23 December 2026 against the dirty local tree:

| Command | Result |
| --- | --- |
| `uv run ruff check src tests scripts evals` | passed |
| `uv run mypy src/evidenceops` | no issues in 73 files |
| `uv run pytest -q` | **57 passed, 3 skipped** |
| `EVIDENCEOPS_TEST_POSTGRES_URL=postgresql+psycopg://evidenceops:evidenceops@localhost:5433/evidenceops uv run pytest -q` | **60 passed** |
| `uv run python scripts/demo.py` | C-17 `contradicted` |
| `uv run alembic current` | `0002_review_durability (head)` against Compose Postgres |

Skipped without the Postgres URL:

- `tests/integration/test_persistence.py::test_postgres_round_trip`
- `tests/integration/test_postgres_review_restart.py::test_postgres_review_survives_new_process`
- `tests/integration/test_postgres_review_restart.py::test_resume_pending_recovers_after_decision_without_resume`

CI on public `main` sets `EVIDENCEOPS_TEST_POSTGRES_URL` and is the 60-test path. The README command `uv run pytest -q` is the 57/3 path unless Postgres is configured.

One warning remains: `save_model_call()` uses `Session.add()` during flush in the fake native runtime test.

Live HIP/CTKG tests were not run.

## 6. Four M0 questions

### 6.1 Can Hermes authenticate and execute a genuine model-backed task?

Split answer.

**Nous / global Hermes config: no.**

- Hermes Agent v0.17.0, commit `0e87c0a41b6d`, Python 3.11.15
- Global config model: `stepfun/step-3.7-flash:free`, provider `nous`
- `~/.hermes/auth.json` is present
- Nous access token: absent
- Nous credential pool length: 0
- Last auth error: `invalid_grant` / `credential_pool_refresh_failure` / `relogin_required=true` at `2026-12-22T23:16:46Z`
- `NOUS_API_KEY` unset
- Global `~/.hermes/config.yaml` was not rewritten

**Local isolated worker: yes, with a dedicated Ollama override.**

- Isolation probe passed. Visible tools: `mcp_evidenceops_search_evidence`, `mcp_evidenceops_resolve_terminology`
- M0 re-ran `scripts/run_hermes_demo.py` with `EVIDENCEOPS_HERMES_LOCAL=1` and `HERMES_MODEL=gpt-oss:20b`
- Result: `GENUINE_INVOCATION`, provider `custom`, model `gpt-oss:20b`, final response present
- The role demo returned `insufficient_evidence` because that isolated assessor prompt did not supply evidence. That is a genuine invocation, not a quality pass
- `gemma3:4b` cannot be the Hermes model: Ollama capabilities are `completion` and `vision`, not `tools`
- `gpt-oss:20b` reports `tools`

A Hermes pass still requires a real invocation. Nous remains blocked until the operator re-authenticates. Local Ollama is the current no-spend genuine path.

### 6.2 Can local MLX provide the first real inference route?

**MLX can infer on this Mac. EvidenceOps cannot yet use it as a first-class route.**

- Host Python imported MLX 0.31.2 and MLX-LM 0.31.3 on GPU
- Cached model `mlx-community/Qwen2.5-1.5B-Instruct-4bit` generated `OK` in a one-shot M0 probe
- Peak memory for that probe: 0.973 GB
- EvidenceOps `.venv` cannot import `mlx`
- `build_provider()` accepts only `fake`, `ollama`, and `openai_compat`
- The already working no-spend EvidenceOps model route is local Ollama, not MLX
- `mlx_lm.server` is installed but was not listening during this audit
- LM Studio was listening on port 1234; it was not used as an EvidenceOps provider

MLX is a feasible later adapter, preferably behind the existing OpenAI-compatible client. It is not the current first wired route.

### 6.3 Can the existing graph pause and resume from a persisted human-review checkpoint?

**Yes, when the Postgres checkpointer is enabled. No, on the process default.**

- `human_review()` creates or reuses a review, then calls LangGraph `interrupt()`
- Resume uses the same `graph_thread_id`
- Review creation is re-entrant: an existing review for the task is reused
- Approve, decline, and request-more-information are implemented
- Decision-persisted / resume-failed recovery exists as `resume_status=pending` plus `reconcile_pending_resumes()`
- M0 Postgres tests passed: restart while awaiting review, and resume-pending recovery
- Default setting remains `EVIDENCEOPS_CHECKPOINTER=memory`
- Default pytest forces memory
- CI also sets `EVIDENCEOPS_CHECKPOINTER=memory`
- Compose API service sets `postgres`

A memory checkpointer is not restart-safe evidence. Durable review is proven only on the explicit Postgres path.

### 6.4 Can the current single-agent baseline be compared fairly against multi-agent execution?

**Not yet, on the recorded native subset.**

The frozen native run used the same four development scenarios and Ollama `gemma3:4b` for A–D:

| Variant | Passed | Denominator |
| --- | --- | --- |
| A | 3 | 4 |
| B | 2 | 4 |
| C | 2 | 4 |
| D | 2 | 4 |

That comparison is not fair enough to decide multi-agent benefit:

1. Variant A is a different workflow. It skips terminology, the assessor node, and the verifier. `DEV-027` expects `human_review_required`. A cannot escalate, so it fails that case for a routing reason, not a quality reason.
2. B/C/D more often returned `human_review_required` on `DEV-015` and `DEV-033`, whose gold label is `contradicted`. The specialist verifier changed the outcome class.
3. Stance assignment remains deterministic even in `native_model` mode.
4. The sample is four cases and one repeat. Variance is unmeasured.
5. Hermes used `gpt-oss:20b`, so it is not paired with the native `gemma3:4b` subset.
6. Held-out mock 120/120 remains offline evidence only.

A fair comparison needs one model-backed single-agent baseline that keeps the same model, the same safety gates, and the same review policy as B/C/D.

## 7. Hermes access state

| State | Value |
| --- | --- |
| Installed | yes |
| Configured | yes, Nous globally; dedicated EvidenceOps home for the worker |
| Authenticated to Nous | no |
| Local model available | yes, Ollama `gpt-oss:20b` |
| Isolation probe | passed in this M0 run |
| Genuine local invocation | passed in this M0 run |
| Contract / quality score | not claimed |
| Benchmark scored | not claimed |

## 8. AWS and cost envelope

- AWS CLI absent; account identity not inspected
- No paid resources created
- Recommended spend remains £0 / $0 AWS until local evidence is accepted
- Local Docker, Postgres, Ollama, and MLX probes incurred no cloud charge
- Details: [COST_MODEL.md](COST_MODEL.md)

## 9. Integration boundaries

1. EvidenceOps owns orchestration, policy, persistence, API, and evaluation.
2. HIP, CTKG, claim-support lab, Hermes, and the reliability benchmark stay in their own trees.
3. Default mode remains mock and credential-free.
4. Native model and Hermes are explicit opt-in worker modes.
5. One LangGraph supervisor remains the controller.

## 10. Blockers and risks

| ID | Type | Detail |
| --- | --- | --- |
| B1 | Verified blocker | Nous Hermes auth is `invalid_grant`; relogin required |
| B2 | Interface gap | HIP `/ask` still generates an answer that EvidenceOps must ignore |
| B3 | Interface gap | CTKG `/normalise` returns no candidates |
| B4 | Environment | AWS CLI absent; no cloud inspection |
| B5 | Wiring gap | MLX works on the host and is not an EvidenceOps provider |
| B6 | Default gap | Restart-safe review requires explicit Postgres checkpoints |
| R1 | Risk | Same-model verifier is a critique pass, not independent validation |
| R2 | Risk | Native A vs C comparison is not yet a fair quality test |
| R3 | Risk | Dirty working tree is ahead of public `main`; public docs/CI do not include this work |
| R4 | Risk | `save_model_call()` flush warning may hide persistence races |

None of these blockers prevent continued local no-spend work. They do prevent a 10/10 or production claim.

## 11. Smallest useful next vertical slice

Keep the mock C-17 demo as the credential-free default.

The next no-spend slice, after this audit, is:

1. Make Postgres checkpoints the documented local review path, and keep memory only for isolated unit tests.
2. Add a fair single-agent model baseline that still runs the same safety and review gates as the specialist routes.
3. Optionally expose MLX through the existing OpenAI-compatible adapter, without adding it to default CI.
4. Keep Hermes on the dedicated local worker until Nous is re-authenticated by the operator.
5. Do not provision AWS.

## 12. Recommended sequence from here

M0 this re-audit → close the fairness and default-durability gaps → optional MLX wiring → larger frozen paired run only after the baseline is comparable → security/failure gates → README/evidence pack from verified results → AWS estimate only after approval.

## 13. Historical E0 note

The original 23 December 2026 E0 audit found an empty `09-evidenceops` slot and recorded HIP, CTKG, Hermes, and benchmark SHAs. Those sibling SHAs were re-checked in this M0 pass and were unchanged. The empty-slot findings are historical. They are not the current EvidenceOps state.
