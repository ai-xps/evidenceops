# Integration status

Recorded 23 December 2026 during M0, updated 24 December 2026. Default remains mock.

| System | Role | Current status |
| --- | --- | --- |
| HIP | Citation retrieval | Mock default. Live HTTP adapter validates `/ask` citations and fails closed on missing provenance. Generated answers remain untrusted. Claim reviews retrieve with `claim_text`. The SYN-042 review question still abstains on live HIP. |
| CTKG | Terminology | Mock default. Live HTTP adapter validates `/normalise` and never invents candidates. Release mismatch abstains. |
| Claim-support lab | Assessment methodology | Not imported. Reference synthetic assessor remains the mock baseline. |
| Native model | Opt-in role worker | Wired for `fake`, `ollama`, and `openai_compat`. Genuine Ollama `gemma3:4b` calls are recorded. |
| MLX | Possible local provider | Host inference works. EvidenceOps has no MLX provider yet. |
| Hermes | Isolated role worker | Installed. Nous auth blocked. Local `gpt-oss:20b` genuine invocation recorded. |
| Reliability benchmark | External harness | Unchanged. EvidenceOps owns `evals/`. |
| AWS | Optional later staging | Prepare-only. CLI absent. No resources created. |

Scoreboards stay separate: `evidenceops_offline`, `evidenceops_model`, `hermes_agent`.
