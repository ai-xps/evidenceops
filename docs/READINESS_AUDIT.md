# Readiness audit — AI-XPS EvidenceOps

Audit date: 23 December 2026. This file is the E0 deliverable. No application code was changed during the audit. Secrets and tokens were not printed.

EvidenceOps is a synthetic teaching and portfolio system. It is not clinically validated and is not for patient care.

## 1. Target workspace

| Item | Observation |
| --- | --- |
| Path | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/09-evidenceops` |
| Git | Not a repository at audit time |
| Contents | Empty except `.kombai/` |
| Competing EvidenceOps implementation | None found |

This empty named slot is the intended home. The `06-PROJECTS/01`–`05` directories exist and are empty. Live AI-XPS application code is not cloned into those slots.

## 2. Repository inventory

| Component | Path | Remote | Branch | HEAD | Working tree |
| --- | --- | --- | --- | --- | --- |
| Healthcare Intelligence Platform | `/Users/ante/Documents/Projects/Learning/healthcare_intel_platform` | `https://github.com/ai-xps/healthcare-intel-platform.git` | `govern-bounded-workflow` | `71d8cbc1fb946c3d2debe3e53101165af0b62093` | clean |
| Clinical Terminology KG | `/Users/ante/Documents/Projects/Learning/clinical_term_KG` | `https://github.com/ai-xps/clinical-term-kg.git` | `main` | `04096f92f00d250c00c2dffc17e05f12f487173c` | clean |
| Claim-support lab | `/Users/ante/Documents/Projects/Learning/llmeval_humanagreement` | `https://github.com/ai-xps/claim-support-lab.git` | `main` | `7abe2d2e8bd07097d8eec73dcf0dae272ce77b88` | dirty: `docs/LINKS.md` |
| Agent Reliability Benchmark | `/Users/ante/Developer/AI-Engineering/06-PROJECTS/07-agent-reliability-benchmark` | `https://github.com/ai-xps/agent-reliability-benchmark.git` | `main` | `fa718f8dbe63cd004482046595a71febde654420` | clean |
| Hermes Agent | `/Users/ante/.hermes/hermes-agent` | `https://github.com/NousResearch/hermes-agent.git` | `main` | `0e87c0a41b6d468c541a0932c6465e0f8b209c23` | untracked `.install_method` only |
| AI Engineering Bridge | `/Users/ante/Documents/Projects/Learning/ai_engineering_bridge` | `https://github.com/ai-xps/ai-engineering-bridge.git` | `main` | `0276e873ba73addb8f12e1a0c74fab977bba1e2b` | markdown map only; no runtime |

## 3. Capability status

| Capability | Status | Evidence |
| --- | --- | --- |
| HIP retrieval | Implemented | HTTP `POST /ask` on `127.0.0.1:8000`; in-process `RagService.retrieve` is not an HTTP route |
| HIP citations | Implemented | `AskResponse.citations[]` with `passage_id`, `document_id`, `version`, `section`, `quote` |
| HIP generated answer | Implemented, untrusted for EvidenceOps | `AskResponse.answer` is extractive/generated text; EvidenceOps must ignore it as claim truth |
| HIP governed claims | Implemented, separate workflow | `POST /govern/claims`; human yes/no; MCP `read_claim_trace` only |
| Terminology authority | Implemented | CTKG HTTP `127.0.0.1:8001`; `POST /normalise`; release `synthetic-acs-2026.12.1` |
| CTKG candidates on HTTP | Unavailable | `NormaliseResult` returns `outcome`, optional `coding`, `qualifiers`, `abstain_reason`, `release_id`, `audit_rule_id`, `safety`. No candidate list |
| Claim/evidence assessment | Partial | Claim-support lab is a Python judge library, not HTTP. Labels: `supported`, `partially_supported`, `contradicted`, `insufficient_evidence`. Exact judge cannot emit `partially_supported` |
| Hermes agent runtime | Partial / blocked | Installed. `~/.hermes/auth.json` present. Logs and benchmark record Nous Portal not configured / no access token. `HERMES_ROOT` and `NOUS_API_KEY` unset in this shell |
| AI-XPS agent runtime in `06-PROJECTS/01` or `04` | Unavailable | Those slots are empty. HIP is not a tool-calling agent |
| Reliability benchmark | Implemented | Adapter protocol `run(scenario, gateway, recorder) -> AdapterResult`. Historical scoreboards: offline 20/20, HIP MCP 7/7 applicable, Hermes 20/20 blocked |
| LangGraph in existing stack | Unavailable | HIP ADR 0012 rejected LangGraph for HIP’s short teaching state machine. No LangGraph found in CTKG or Hermes |
| AWS / Terraform | Partial / not inspectable | HIP has a manual App Runner runbook. No `.tf` in HIP. `aws` CLI is not installed on this machine |
| Docker | Available | Docker 29.5.3, Compose v5.1.4 |
| Default Python | Mismatch | Shell `python3` is 3.10.11. HIP, CTKG, claim lab and the benchmark require Python >= 3.12. EvidenceOps must pin 3.12 via `uv`. CPython 3.12 was not present in `uv python list` at audit time |

## 4. Interface map

### Healthcare Intelligence Platform

Files:

- `src/hip/api.py` — FastAPI routes
- `src/hip/models.py` — `AskRequest`, `AskResponse`, `Citation`
- `src/hip/service.py` — `RagService.retrieve` / `ask`
- `src/hip/auth.py` — optional `X-API-Key` when `HIP_API_KEY` is set
- `data/synthetic/northmere-acs-chest-pain.md` — fictional ACS note used by SYN-042

HTTP:

- `GET /health`, `GET /documents`
- `POST /ask` with `question` max 500 characters
- `POST /govern/claims`, `POST /govern/claims/{trace_id}/decision`, `GET /govern/claims/{trace_id}`
- `POST /mcp` for `read_claim_trace` only

EvidenceOps live adapter: call `POST /ask`, map citations, discard `answer` and `generator`. Do not add a HIP `/retrieve` route in this project. Do not import HIP packages as the default path.

Teaching fact used by fixtures: the ACS overview states that chest pain is a finding, not a descendant of acute coronary syndrome. Document `northmere-acs-chest-pain`, version `1`.

### Clinical Terminology Knowledge Graph

Files:

- `src/ctkg/api.py`
- `src/ctkg/models.py` — `NormaliseResult`, `Coding`
- `src/ctkg/normaliser.py`

HTTP:

- `GET /health`, `GET /concepts`, `GET /concepts/{id}`
- `POST /normalise` `{surface, release_id?}`
- `GET /releases/{id}`, `GET /mappings/accepted`
- ECL/SPARQL remain off unless enabled

Observed normalisation behaviour from CTKG tests:

- `No chest pain` matches `CTKG-ACS-0010` with a negation qualifier
- `severe left-sided chest pain` matches `CTKG-ACS-0010` with severity and laterality
- `chest pain ???` abstains with `qualifier_unparsed`

FHIR CodeSystem: `https://clinical-term-kg.local/fhir/CodeSystem/synthetic-acs`. Chest pain concept key `concept:chest-pain`, local code `CTKG-ACS-0010`. ACS code `CTKG-ACS-0001`.

EvidenceOps must not invent candidates after an abstention.

### Claim-support lab

- CLI `llmeval`
- Judges in `src/llmeval/evaluators/`
- Not an HTTP service
- EvidenceOps v1 uses a labelled synthetic reference assessor aligned to the lab labels

### Agent Reliability Benchmark

- CLI `python -m agent_reliability`
- Adapters: `offline`, `hermes`, `ai_xps` (HIP MCP)
- Recorded 22 December 2026 in `docs/RESULTS.md`:
  - Offline harness 20/20
  - HIP MCP 7/7 applicable, 13 unsupported
  - Hermes 20/20 blocked: `No access token found for Nous Portal login.`
- `pytest -q`: 19 passed on that date
- No `.github/workflows` in-tree

EvidenceOps will keep this repository unchanged. Evaluation scenarios live in EvidenceOps and emit the same `AdapterResult` shape on scoreboard `evidenceops_offline`.

### Hermes

- Runtime path: `/Users/ante/.hermes/hermes-agent/run_agent.py`
- Benchmark adapter: `src/agent_reliability/adapters/hermes.py`
- Auth file present; model-backed run still blocked by Nous Portal configuration
- EvidenceOps Hermes adapter must return `blocked` rather than a canned tool choice labelled as Hermes

## 5. Tests and CI baseline

| Repository | Tests | CI |
| --- | --- | --- |
| HIP | `pytest -q` with `HIP_EMBEDDER=hash` | `.github/workflows/ci.yml` |
| CTKG | `pytest -q` | `.github/workflows/ci.yml` |
| Claim-support lab | `pytest -q` | present in that repo |
| Reliability benchmark | documented `19 passed` on 22 December 2026 | no workflow in-tree |
| EvidenceOps | none at audit time | none |

This audit did not re-run HIP/CTKG suites. Status above is from repository layout and recorded benchmark results.

## 6. Hermes access state

- Hermes installed: yes
- `~/.hermes/auth.json` present: yes (contents not inspected beyond presence)
- Nous Portal configured for a genuine agent run: no, based on Hermes error logs (`Nous Portal not configured`) and the benchmark’s recorded blocker
- Safe claim: model-backed Hermes is blocked until a genuine configured run succeeds

## 7. AWS and deployment envelope

- `aws` CLI: absent
- Account identity, profiles and existing resources: not inspected because the CLI is missing
- Paid resources created: none
- HIP cloud path: manual App Runner runbook, not Terraform
- EvidenceOps cloud work remains prepare-only: Terraform fmt/validate, no apply

## 8. Local environment

- Docker and Compose available
- `uv` 0.11.21 available
- Default `python3` is 3.10.11 and must not be used for EvidenceOps
- Python 3.12 must be installed with `uv python install 3.12`

## 9. Integration boundaries

1. EvidenceOps owns orchestration, policy, persistence, API and evaluation.
2. HIP, CTKG, claim-support lab, Hermes and the reliability benchmark stay in their own trees.
3. Default EvidenceOps mode is mock adapters and synthetic fixtures.
4. Live mode talks HTTP to HIP and CTKG when those services are healthy.
5. One LangGraph `StateGraph` is the EvidenceOps controller. Hermes and AI-XPS remain role-worker adapters.

## 10. Blockers and risks

| ID | Type | Detail |
| --- | --- | --- |
| B1 | Verified blocker | Hermes model-backed execution blocked by missing Nous Portal access |
| B2 | Interface gap | HIP has no retrieve-only HTTP route; `/ask` also generates an answer |
| B3 | Interface gap | CTKG `/normalise` returns no candidates |
| B4 | Environment | AWS CLI absent; no cloud inspection or apply |
| B5 | Environment | Python 3.12 not the default interpreter |
| R1 | Risk | Same-model verifier is a critique pass, not independent validation |
| R2 | Risk | Empty `06-PROJECTS/01`–`05` slots could be mistaken for missing capability; real code is under Documents/Learning |

None of these blockers prevent a mock-by-default local vertical slice.

## 11. Smallest useful vertical slice

Authenticated synthetic request for case `SYN-042` / claim `C-17`:

1. Create a durable task.
2. Route a standard claim review.
3. Retrieve fictional ACS evidence and resolve `chest pain`.
4. Assess the claim `Chest pain is a descendant of acute coronary syndrome.` as contradicted by the ACS overview.
5. Return citations, an inspectable execution plan, and a persisted trace.

Default path uses mock adapters. No live model, no Hermes pass, no AWS spend.

## 12. Recommended sequence

E0 audit (this file) → scaffold Python 3.12 package → freeze contracts → policy gateway → persistence → adapters → one LangGraph controller → API/local slice → orchestration comparison → evaluation and drills → Terraform/CI prepare-only → README and public documentation.
