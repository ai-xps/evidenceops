# Concerns register

| ID | Severity | Status | Detail |
| --- | --- | --- | --- |
| C1 | High | Mitigated locally | Nous Hermes is not logged in; genuine Hermes used local `gpt-oss:20b` in a dedicated home |
| C2 | Medium | Mitigated | HIP `/retrieve` is preferred; `/ask` answers are ignored; citations only |
| C3 | Medium | Mitigated | CTKG candidates are never invented |
| C4 | Medium | Accepted limitation | AWS CLI absent; Terraform prepare-only |
| C5 | Medium | Accepted limitation | Same-model verifier is not independent validation |
| C6 | Low | Mitigated | Local tokens are labelled non-production |
| C7 | Medium | Open | Fair native rerun scored 21/96 for every variant; most gold contradicted claims escalated to review |
| C8 | Medium | Open | Native `gemma3:4b` and Hermes `gpt-oss:20b` are not a paired model comparison |
| C9 | High | Mitigated | Primary A now shares verifier/review gates. Fair native A/B/C/D results are tied; historical 3/4 table is not a ranking |
| C10 | High | Mitigated in CI | Durable review requires Postgres checkpoints. CI and `validate.sh` now run the Postgres checkpointer path. Memory remains the unit-test default and is not restart-safe |
| C11 | Medium | Mitigated | MLX is an explicit EvidenceOps provider through `mlx_lm.server`. The SYN-042 probe escalated to human review and is not a quality score |
| C12 | Medium | Closed | Implementation was published on `main` `a5fd8f6`; remaining work is fairness, sample size, and residual gates |
| C13 | High | Mitigated | Live HIP `/ask` still abstains on the SYN-042 review question. Claim reviews retrieve with `claim_text` through `/retrieve`, which returns versioned ACS citations. The review question itself remains a live `/ask` abstention. |

No undisposed critical integrity finding is recorded for the tested local environment, subject to [verification.md](verification.md).
