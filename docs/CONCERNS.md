# Concerns register

| ID | Severity | Status | Detail |
| --- | --- | --- | --- |
| C1 | High | Mitigated locally | Nous Hermes auth is `invalid_grant`; genuine Hermes used local `gpt-oss:20b` in a dedicated home |
| C2 | Medium | Mitigated | HIP `/ask` answer is ignored; citations only |
| C3 | Medium | Mitigated | CTKG candidates are never invented |
| C4 | Medium | Accepted limitation | AWS CLI absent; Terraform prepare-only |
| C5 | Medium | Accepted limitation | Same-model verifier is not independent validation |
| C6 | Low | Mitigated | Local tokens are labelled non-production |
| C7 | Medium | Open | Native paired benchmark used four cases and one repeat |
| C8 | Medium | Open | Native `gemma3:4b` and Hermes `gpt-oss:20b` are not a paired model comparison |
| C9 | High | Open | Variant A skips the verifier, so A 3/4 vs C 2/4 is not a fair quality comparison |
| C10 | High | Open | Durable review requires Postgres checkpoints; memory remains the default and CI setting |
| C11 | Medium | Open | MLX works on the host and is not wired into EvidenceOps |
| C12 | Medium | Open | Current implementation is uncommitted; public `main` remains the earlier mock snapshot |

No undisposed critical integrity finding is recorded for the tested local environment, subject to [verification.md](verification.md).
