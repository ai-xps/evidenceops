# Integration status

Recorded 23 December 2026 during M0. Default remains mock.

| System | Role | Current status |
| --- | --- | --- |
| HIP | Citation retrieval | Mock default. Live HTTP adapter exists and stays unused unless enabled. Generated answers remain untrusted. |
| CTKG | Terminology | Mock default. Live HTTP adapter exists. Candidates are not invented. |
| Claim-support lab | Assessment methodology | Not imported. Reference synthetic assessor remains the mock baseline. |
| Native model | Opt-in role worker | Wired for `fake`, `ollama`, and `openai_compat`. Genuine Ollama `gemma3:4b` calls are recorded. |
| MLX | Possible local provider | Host inference works. EvidenceOps has no MLX provider yet. |
| Hermes | Isolated role worker | Installed. Nous auth blocked. Local `gpt-oss:20b` genuine invocation recorded. |
| Reliability benchmark | External harness | Unchanged. EvidenceOps owns `evals/`. |
| AWS | Optional later staging | Prepare-only. CLI absent. No resources created. |

Scoreboards stay separate: `evidenceops_offline`, `evidenceops_model`, `hermes_agent`.
