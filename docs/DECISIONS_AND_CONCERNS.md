# Decisions and concerns

M0 re-audit, 23 December 2026.

## Decisions

1. Keep mock mode as the default. Genuine model and Hermes runs stay opt-in.
2. Keep one LangGraph supervisor. Native and Hermes workers cannot own review or routing.
3. Fail closed if a configured model or Hermes worker is unavailable. Do not silently substitute the reference assessor.
4. Isolate Hermes in a subprocess with a dedicated home. Do not rewrite `~/.hermes/config.yaml`.
5. Expose only `search_evidence` and `resolve_terminology` through MCP.
6. Report mock, native-model, and Hermes results on separate scoreboards.
7. Spend £0 on AWS until local evidence is accepted.
8. Treat historical M0 dirty-tree notes as provenance. Current published baseline is `3c0eba6`.

## Concerns

See [CONCERNS.md](CONCERNS.md). Ranked M0 issues:

1. Prefer the simpler A route unless a later measured gain appears. Fair native A/B/C/D all scored 21/96.
2. Restart-safe review is proven only with Postgres checkpoints; memory remains the process and CI default.
3. Nous Hermes authentication is blocked; local Ollama is a different backend and model.
4. MLX can infer locally but is not an EvidenceOps provider.
5. Public CI on `3c0eba6` proves the mock path only. It does not prove native-model quality, Hermes comparative quality, or cloud readiness.
6. Live HIP still abstains on the published SYN-042 review question. Claim reviews retrieve with `claim_text`. Do not treat that as clinical retrieval quality.

## Assumptions

- Teaching cases remain synthetic.
- Local Ollama is available for opt-in genuine runs.
- Paid providers stay unused unless explicitly approved.
- The operator, not EvidenceOps, must re-authenticate Nous if that backend is required.
