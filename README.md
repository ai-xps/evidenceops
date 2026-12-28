# AI-XPS EvidenceOps


Portfolio context: see the [AI-XPS Portfolio Capability Map](https://github.com/ai-xps/ai-engineering-bridge/blob/main/PORTFOLIO_CAPABILITY_MAP.md) for this repository's role, related engineering capabilities, reviewer evidence and current claim boundaries.

Expert Health Systems: this repository remains the later supervisor for the synthetic ACS teaching slice. See [docs/expert-health-systems/README.md](docs/expert-health-systems/README.md).

[![CI](https://github.com/ai-xps/evidenceops/actions/workflows/ci.yml/badge.svg)](https://github.com/ai-xps/evidenceops/actions/workflows/ci.yml)
[![Docs](https://github.com/ai-xps/evidenceops/actions/workflows/docs.yml/badge.svg)](https://github.com/ai-xps/evidenceops/actions/workflows/docs.yml)
[![Nightly](https://github.com/ai-xps/evidenceops/actions/workflows/nightly.yml/badge.svg)](https://github.com/ai-xps/evidenceops/actions/workflows/nightly.yml)

Bounded multi-agent evidence review for **synthetic healthcare teaching cases**.

**Teaching and portfolio system. Not production-ready. Not clinically validated. Not for patient care.** See [SAFETY.md](SAFETY.md).

Public repository: [https://github.com/ai-xps/evidenceops](https://github.com/ai-xps/evidenceops)

**Reviewing this project?** Start with the [10-minute portfolio review](docs/PORTFOLIO_REVIEW.md). For the aim, objectives, and success criteria, read [docs/PROJECT.md](docs/PROJECT.md).

## Related public repositories

These stay separate. EvidenceOps talks to HIP and CTKG over HTTP. It does not import their packages as the default path.

| Repository | Role here |
| --- | --- |
| [healthcare-intel-platform](https://github.com/ai-xps/healthcare-intel-platform) | Citation retrieval via `POST /retrieve`, with `/ask` fallback. Generated answers are ignored. |
| [clinical-term-kg](https://github.com/ai-xps/clinical-term-kg) | Terminology via `POST /normalise`. Candidates are never invented. |
| [agent-reliability-benchmark](https://github.com/ai-xps/agent-reliability-benchmark) | Separate tool-use reliability harness. EvidenceOps owns `evals/`. |
| [llm-inference-benchmark](https://github.com/ai-xps/llm-inference-benchmark) | Separate local inference measurements. Not an EvidenceOps scoreboard. |

## Purpose and status

EvidenceOps shows whether a claim about a fictional Northmere case is supported by cited teaching evidence, with policy, traces, and human review.

Status on 24 December 2026: mock-by-default remains the default. Live HIP prefers `POST /retrieve` and falls back to `/ask` only on 404. Live `/normalise` payloads are schema-checked and fail closed. Claim reviews retrieve with `claim_text`. Genuine local Ollama, MLX, and isolated Hermes runs are recorded separately. AWS work is prepare-only. This is not production-ready and not clinically validated.

## Capabilities and non-goals

Capabilities:

- Authenticated task API with idempotency
- One LangGraph controller and five bounded roles
- Deny-by-default tool gateway
- Mock and live HTTP adapters for HIP citations and CTKG normalisation
- Durable human review interrupt, request-more-information, and restart-safe resume
- Development and held-out evaluation with separate mock, native-model, and Hermes scoreboards

Non-goals:

- Clinical decision support or patient data
- Editing HIP, CTKG, claim-support lab, Hermes, or the reliability benchmark trees
- Terraform apply, cloud deploy, or paid model calls

## Quick start

Python 3.12 and `uv` are required.

```bash
uv python install 3.12
uv sync --extra dev
cp .env.example .env
uv run pytest -q
uv run python scripts/demo.py
```

The demo runs SYN-042 / C-17 in mock mode and should print outcome `contradicted`.

Durable human-review restart requires Compose Postgres checkpoints:

```bash
docker compose up -d postgres
uv run alembic upgrade head
EVIDENCEOPS_CHECKPOINTER=postgres uv run uvicorn evidenceops.api.app:create_app --factory --port 8081
```

Port `8080` is often occupied locally. The operator API uses `8081`. `docker compose up` for the API service already sets `EVIDENCEOPS_CHECKPOINTER=postgres` and publishes host port `8081`. Memory checkpoints used by unit tests are not restart-safe.

The live production-style loop is:

```bash
bash scripts/run_local_loop.sh
```

That loop uses Compose Postgres, live HIP/CTKG, default CTKG terminology, then an opt-in `snomed_uk` pass when local Snowstorm is healthy. Claim reviews retrieve with `claim_text`. See [docs/SNOMED_UK.md](docs/SNOMED_UK.md).

## Architecture

One FastAPI service owns orchestration, policy, persistence, and evaluation. Graph nodes never call HIP or CTKG directly. Every tool call goes through `tools/gateway.py`.

Details: [docs/architecture.md](docs/architecture.md).

## Orchestration

Variants A/B/C/D share one compiled graph and the same verifier/review envelope. Default variant C fans out evidence retrieval and terminology analysis, then assesses and verifies. A is a single evidence worker. A0 is a labelled no-verifier ablation and is not a primary baseline.

Details: [docs/orchestration.md](docs/orchestration.md).

## Example request and response

```json
{
  "case_id": "SYN-042",
  "claim_id": "C-17",
  "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
  "claim_text": "Chest pain is a descendant of acute coronary syndrome."
}
```

```json
{
  "task_id": "c4d54063-f325-4300-b375-ccc24359fe02",
  "trace_id": "8450eb7d-2407-49e2-9d59-6fe72a8100ac",
  "outcome": "contradicted",
  "citations": [
    {
      "evidence_id": "c4d54063-f325-4300-b375-ccc24359fe02:e:ev-acs-overview",
      "source_id": "northmere-acs-chest-pain",
      "source_version": "1",
      "passage_id": "passage:northmere-acs-chest-pain#acs-overview",
      "section": "ACS overview",
      "excerpt": "In this fictional teaching note, acute coronary syndrome is a parent disorder label. Myocardial infarction, non-ST elevation myocardial infarction, and unstable angina sit under that parent in the synthetic terminology. Chest pain is a finding, not a descendant of acute coronary syndrome. Related fictional findings in this slice include radiation of pain to arm, dyspnoea, and diaphoresis. Related fictional observables include electrocardiogram and troponin. No causal claims are made.",
      "locator": "passage:northmere-acs-chest-pain#acs-overview",
      "retrieved_at": "2026-12-23T00:00:00Z",
      "retrieval_config_hash": "mock-retrieval-v1",
      "stance": "contradicting",
      "provenance": {
        "adapter": "mock_hip",
        "hip_answer_ignored": true,
        "query": "Chest pain is a descendant of acute coronary syndrome.",
        "case_id": "SYN-042"
      }
    }
  ],
  "assessment": {
    "claim_id": "C-17",
    "status": "contradicted",
    "supporting_evidence_ids": [],
    "contradicting_evidence_ids": [
      "c4d54063-f325-4300-b375-ccc24359fe02:e:ev-acs-overview"
    ],
    "missing_evidence": [],
    "rationale": "The fictional ACS overview states that chest pain is a finding, not a descendant of acute coronary syndrome.",
    "uncertainty": "low",
    "limitations": [
      "reference_synthetic assessor, not a clinical judgement",
      "claim-support lab is not imported in v1"
    ],
    "implementation": "reference_synthetic"
  },
  "terminology": {
    "query": "chest pain",
    "release_id": "synthetic-acs-2026.12.1",
    "outcome": "matched",
    "selected_concept_id": "CTKG-ACS-0010",
    "coding": {
      "system": "https://clinical-term-kg.local/fhir/CodeSystem/synthetic-acs",
      "code": "CTKG-ACS-0010",
      "display": "Chest pain",
      "key": "chest-pain"
    },
    "candidates": [],
    "qualifiers": [],
    "ambiguity": false,
    "abstain_reason": null,
    "audit_rule_id": "rule:normalise-v1",
    "provenance": {
      "adapter": "mock_ctkg",
      "concept_key": "concept:chest-pain"
    }
  },
  "execution_plan": {
    "route": "standard",
    "reason": "claim assessment needs source evidence and terminology",
    "roles_invoked": [
      "evidence_researcher",
      "terminology_analyst",
      "claim_assessor",
      "independent_verifier"
    ],
    "roles_skipped": {},
    "parallel_groups": [
      [
        "evidence_researcher",
        "terminology_analyst"
      ]
    ],
    "budget_configured": {
      "wall_clock_seconds": 60,
      "max_tool_calls": 20,
      "revision_limit": 2,
      "max_concurrency": 3
    },
    "budget_used": {
      "wall_clock_seconds": 60,
      "max_tool_calls": 20,
      "revision_limit": 2,
      "max_concurrency": 3,
      "tool_calls_used": 3,
      "revisions_used": 0
    },
    "verifier_disposition": "accept",
    "revision_count": 0,
    "escalation": null,
    "model_runtime_ids": [
      "offline_mock"
    ],
    "evidence_refs": [
      "c4d54063-f325-4300-b375-ccc24359fe02:e:ev-acs-overview"
    ],
    "variant": "C"
  },
  "limitations": [
    "Synthetic teaching system. Not clinically validated. Not for patient care.",
    "HIP generated answers are ignored; citations only."
  ],
  "safety": {
    "clinical_use": false,
    "validation": "not_clinically_validated",
    "synthetic_only": true
  }
}
```

Submit with:

```bash
curl -s http://127.0.0.1:8081/api/v1/tasks \
  -H "Authorization: Bearer local-analyst-token" \
  -H "Idempotency-Key: demo-c17" \
  -H "Content-Type: application/json" \
  -d @fixtures/syn-042/c17-request.json
```

## Integration matrix

| System | Role in EvidenceOps | Default |
| --- | --- | --- |
| HIP | Citation retrieval via `POST /retrieve`; `/ask` fallback; generated answer ignored | mock |
| CTKG | Terminology via `POST /normalise`; no invented candidates | mock |
| Local Snowstorm | Opt-in UK SNOMED CT lookup when `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk` | opt-in |
| Claim-support lab | Not imported; reference synthetic assessor used | local |
| Native model | Provider-neutral structured role workers | opt-in `native_model` |
| Hermes | Isolated role-worker with allowlisted MCP tools | opt-in `hermes` |
| Reliability benchmark | Unchanged; EvidenceOps owns `evals/` | n/a |

## Configuration

Copy `.env.example`. Important settings:

- `EVIDENCEOPS_INTEGRATION_MODE=mock`
- `EVIDENCEOPS_VARIANT=C`
- `EVIDENCEOPS_DATABASE_URL` uses Compose Postgres on port 5433
- Local tokens are non-production examples

## Development and tests

```bash
bash scripts/validate.sh
```

`scripts/validate.sh` runs Ruff, mypy, pytest, README checks, scenario generation and the mock held-out suite. Equivalent individual commands remain:

```bash
uv run ruff check src tests scripts evals
uv run mypy src/evidenceops
uv run pytest -q
uv run python scripts/check_readme.py
```

## Evaluation

```bash
uv run python evals/generate_scenarios.py
uv run python evals/run_orchestration_compare.py
uv run python evals/run_heldout.py
```

Optional genuine local runs, not part of default CI:

```bash
EVIDENCEOPS_WORKER_MODE=native_model EVIDENCEOPS_MODEL_PROVIDER=ollama EVIDENCEOPS_MODEL_NAME=gemma3:4b \
  uv run python scripts/run_native_model_demo.py
EVIDENCEOPS_MODEL_PROVIDER=ollama EVIDENCEOPS_MODEL_NAME=gemma3:4b \
  uv run python evals/run_model_benchmark.py
EVIDENCEOPS_HERMES_LOCAL=1 HERMES_MODEL=gpt-oss:20b \
  uv run python scripts/run_hermes_demo.py
```

Recorded results: [docs/RESULTS.md](docs/RESULTS.md). Mock, native-model, and Hermes denominators stay separate. The historical four-case native table is unfair; the current fair native comparison is a null 21/96 result for A/B/C/D.

## Security

Unauthenticated requests return 401. Cross-tenant task reads return `404 {"detail":"task not found"}`. Injection text is stored as data. See [docs/security.md](docs/security.md) and the [threat-to-test matrix](docs/THREAT_TEST_MATRIX.md).

## Operations

Health: `GET /health/live` and `GET /health/ready`. Metrics: `GET /metrics`. Trace: `GET /api/v1/tasks/{task_id}/trace`. See [docs/operations.md](docs/operations.md).

## AWS and Terraform

`infra/terraform` is prepare-only for `eu-west-2`. CI runs `fmt` and `validate`. The release workflow never applies. This repository does not deploy. AWS/cloud stays 7.5/10 and production operations stays 6.5/10 until the Notion exit gates are evidenced. See [docs/AWS_STAGING.md](docs/AWS_STAGING.md) and [docs/CAPABILITY_GATES.md](docs/CAPABILITY_GATES.md).

## Limitations and FAQ

Read [docs/limitations.md](docs/limitations.md) and [docs/faq.md](docs/faq.md) before using any score as a product claim.

## Further documentation

- [docs/PROJECT.md](docs/PROJECT.md) — aim and objectives
- [docs/PORTFOLIO_REVIEW.md](docs/PORTFOLIO_REVIEW.md) — short public walkthrough
- [docs/SETUP.md](docs/SETUP.md) — install and Compose
- [docs/SNOMED_UK.md](docs/SNOMED_UK.md) — featured opt-in licensed UK SNOMED CT path
- [docs/AWS_STAGING.md](docs/AWS_STAGING.md) — `eu-west-2` prepare-only staging sketch
- [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) — prepare-only AWS trust boundaries
- [docs/THREAT_TEST_MATRIX.md](docs/THREAT_TEST_MATRIX.md) — OWASP-themed controls mapped to tests
- [docs/CAPABILITY_GATES.md](docs/CAPABILITY_GATES.md) — AWS 7.5 and operations 6.5 remain until evidence exists
- [docs/RUNBOOK.md](docs/RUNBOOK.md) — local start, restore, and rollback
- [docs/READINESS_AUDIT.md](docs/READINESS_AUDIT.md) — E0 audit
- [docs/PORTFOLIO_READINESS_AUDIT.md](docs/PORTFOLIO_READINESS_AUDIT.md) — 24 December 2026 portfolio matrix
- [docs/CONCERNS.md](docs/CONCERNS.md) — concerns register
- [docs/verification.md](docs/verification.md) — command evidence
- [docs/SCORECARD.md](docs/SCORECARD.md) — implementation scorecard
- [docs/DECISIONS_AND_CONCERNS.md](docs/DECISIONS_AND_CONCERNS.md) — decisions and residual risks
- [docs/RELEASE_GATES.md](docs/RELEASE_GATES.md) — local release gates
- [docs/adr/0001-langgraph-vs-hip-state-machine.md](docs/adr/0001-langgraph-vs-hip-state-machine.md) — ADR 0001
