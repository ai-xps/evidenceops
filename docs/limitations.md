# Limitations

- Synthetic teaching cases only. Not clinically validated.
- Default runs use mock HIP and CTKG adapters.
- Mock mode uses `reference_synthetic`, not the claim-support lab.
- A same-process or same-model verifier is a critique pass, not independent clinical validation.
- Native-model evidence is local Ollama `gemma3:4b`. The historical four-case paired subset used an unfair A baseline. The fair 32-case, 3-repeat rerun scored 21/96 for A, B, C and D.
- Hermes evidence is local isolated `gpt-oss:20b`. Nous auth still requires relogin.
- `gemma3:4b` cannot drive Hermes tools. `qwen3:8b` is below the Hermes 64K context minimum.
- AWS CLI was absent during implementation. Terraform is prepare-only for `eu-west-2`. Licensed SNOMED CT is not part of the AWS sketch.
- Live HIP prefers `POST /retrieve`. Older HIP processes that lack that route fall back to `/ask`. Generated answers remain unused.
- Live HIP `/ask` abstains on the published SYN-042 review question. Claim reviews therefore retrieve with `claim_text`. Live `/retrieve` returns fused passages for the review wording; those passages are not a claim assessment. Mock fixtures ignore query wording.
- The MLX provider is wired through `mlx_lm.server` on port 8082. A missing server fails closed. The 24 December 2026 SYN-042 MLX probe made genuine calls and escalated to human review. That is not a quality score.
- CTKG `/normalise` returns no candidates.
- Opt-in `snomed_uk` lookup is a local licensed teaching path. It is featured in the operator loop, it is not clinical coding, and it does not change the default CTKG contract. Four local map keys still abstain. UK ACS hierarchy on the loaded release does not copy the synthetic CTKG slice.
- Offline A/B/C/D numbers are mock measurements. Native paired numbers remain a local sample, not a clinical result.
- Memory checkpoints are not restart-safe. Durable review uses the Compose Postgres operator path.
