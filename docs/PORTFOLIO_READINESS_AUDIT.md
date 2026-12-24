# Portfolio readiness audit — 24 December 2026

Read-only inspection first, then one P1 increment. This is not a production-ready or clinical claim. Synthetic teaching systems only.

## Repository matrix

| Repo | Local path | Branch | HEAD | Dirty | CI | Local tests this session |
| --- | --- | --- | --- | --- | --- | --- |
| EvidenceOps | `06-PROJECTS/09-evidenceops` | `main` | `4c40d79` increment, later docs on `main` | clean after publication | CI [51566206978](https://github.com/ai-xps/evidenceops/actions/runs/51566206978) and nightly [51566864830](https://github.com/ai-xps/evidenceops/actions/runs/51566864830) succeeded | 85 passed with Postgres and live HIP/CTKG |
| Healthcare Intelligence Platform | `~/Documents/Projects/Learning/healthcare_intel_platform` | `govern-bounded-workflow` | `71d8cbc` | clean | `main` CI success on `0c7c541` | 64 passed on the checked-out branch |
| Clinical Terminology KG | `~/Documents/Projects/Learning/clinical_term_KG` | `main` | `04096f9` | clean | CI success | 49 passed; projection wrote 35 concepts |
| Agent Reliability Benchmark | `06-PROJECTS/07-agent-reliability-benchmark` | `main` | `141621b` | clean after CI publication | CI [51566528526](https://github.com/ai-xps/agent-reliability-benchmark/actions/runs/51566528526) succeeded after cloning HIP and skipping absent Hermes | 19 passed locally; offline 20/20 |
| LLM Inference Benchmark | `06-PROJECTS/08-llm-inference-benchmark` | `main` | `49e71f7` | **77 dirty paths of unpublished local work** | published CI success on `49e71f7` | dirty-tree unit tests 55 passed; not treated as published evidence |

HIP local `main` is `0c6f39a`, behind `origin/main` `0c7c541`. The checked-out branch is the governed-workflow branch, not default `main`.

## Evidence mismatches

- EvidenceOps README and several status docs still named `a5fd8f6` after public `main` moved to `3c0eba6`.
- SETUP.md claimed live HIP/CTKG tests marked `live`, but no such tests existed.
- Live HIP adapter previously substituted `unknown` for missing citation provenance.
- Agent Reliability Benchmark has no CI workflow.
- Inference benchmark Notion still described NVIDIA/x86 as pending, while the dirty local tree contains unpublished Colab T4 and x86_64 smoke notes. Those notes are not published evidence.
- CTKG Notion callout still described HIP PR #1 as unmerged; GitHub later merged that work. The project Status remains Done for the bounded synthetic slice.

## P1 critical path after this audit

1. Keep mock default and reconcile published SHA claims. Published as `4c40d79`.
2. Fail closed on live HIP/CTKG payloads. Implemented and tested locally.
3. Live retrieval query: claim reviews now retrieve with `claim_text`. The SYN-042 review question still abstains on live HIP.
4. Durable Postgres operator drills remain required; memory is still the process default.
5. PR/nightly offline gates: nightly workflow is on public `main`. Manual dispatch [51566864830](https://github.com/ai-xps/evidenceops/actions/runs/51566864830) succeeded. The scheduled 02:00 UTC run has not happened yet.
6. P2 EvidenceOps adapter and P3 hardware publication stay behind P1. Do not overwrite the dirty inference tree.

## Pushbacks

- EvidenceOps `4c40d79` and the ARB CI follow-up were pushed to public `main`.
- No paid model call, GPU rental, Terraform apply, or cloud deploy.
- P3 unpublished Colab notes were inspected only.
- Hermes Nous Portal remains unauthenticated: `No access token found for Nous Portal login.`
- Full portfolio completion is not claimed.
