# Integration status

Recorded 23 December 2026 during M0, updated 24 December 2026. Default remains mock.

| System | Role | Current status |
| --- | --- | --- |
| HIP | Citation retrieval | Mock default. Live HTTP adapter prefers `/retrieve`, falls back to `/ask` on 404, and fails closed on missing provenance. Generated answers remain untrusted. Claim reviews retrieve with `claim_text`. |
| CTKG | Terminology | Mock default. Live HTTP adapter validates `/normalise` and never invents candidates. Release mismatch abstains. |
| Local Snowstorm | Opt-in UK SNOMED CT | Featured opt-in path when `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk`. Fail closed. Does not replace default CTKG. RF2 stays local. |
| Claim-support lab | Assessment methodology | Not imported. Reference synthetic assessor remains the mock baseline. |
| Native model | Opt-in role worker | Wired for `fake`, `ollama`, `openai_compat`, and `mlx`. Genuine Ollama `gemma3:4b` calls are recorded. |
| MLX | Opt-in local provider | `EVIDENCEOPS_MODEL_PROVIDER=mlx` talks to `mlx_lm.server` on `127.0.0.1:8082`. Missing server fails closed. The 24 December 2026 SYN-042 probe made genuine calls and escalated to human review. |
| Hermes | Isolated role worker | Installed. Nous auth blocked. Local `gpt-oss:20b` genuine invocation recorded. |
| Reliability benchmark | External harness | Unchanged. EvidenceOps owns `evals/`. |
| AWS | Optional later staging | `eu-west-2` prepare-only. `enable_paid_resources=false`. No resources created. SNOMED RF2 is not uploaded. |

Scoreboards stay separate: `evidenceops_offline`, `evidenceops_model`, `hermes_agent`.
