# Implementation status

M0 re-audit: 23 December 2026. Local working tree is dirty and ahead of public `main` `e587218`.

| Stage | Status | Evidence |
| --- | --- | --- |
| M0 / E0 audit | Done for this dirty checkout | [READINESS_AUDIT.md](READINESS_AUDIT.md), [ENVIRONMENT.md](ENVIRONMENT.md) |
| Mock scaffold and API slice | Done | demo C-17 `contradicted`; 57 passed / 3 skipped without Postgres URL |
| E20 review durability | Partial | Postgres restart tests passed when the URL is set; process default remains memory |
| E18 native model runtime | Partial | Ollama adapter and genuine calls exist; MLX is not wired; default remains mock |
| E19 Hermes isolation | Partial | local genuine invocation recorded; Nous auth still blocked |
| E21 model benchmark | Partial | 4-case native subset recorded; A vs C is not yet a fair quality comparison |
| E22 release gates | Partial | local tests passed; public `main` does not contain the uncommitted work |
| E23 portfolio pack | Partial | some docs updated; README still needs a clean-checkout verification of the dirty tree |
| M6 AWS | Not started | prepare-only; $0 spend |

Next action: keep mock default, make durable review the documented local path, and replace variant A with a fair model-backed single-agent baseline before claiming a multi-agent result.
