# Orchestration

One compiled graph serves variants A, B, C, D, and the labelled A0 ablation.

| Variant | Behaviour |
| --- | --- |
| A | Fair single-agent baseline. One evidence worker. Terminology specialist is skipped. Assessor, verifier, citation checks, policy and human review still run for claim tasks. |
| B | Same specialists as C, but evidence then terminology run sequentially. |
| C | Standard or complex parallel fan-out, assessor, verifier. Default. |
| D | C plus provenance-aware cache and duplicate-query collapse. Model routing stays off in offline mode. |
| A0 | Historical no-verifier ablation. Claim scoring happens in `finalise`. Excluded from primary ranking. |

Routes:

- `simple`: no claim
- `standard`: claim present
- `complex`: at least two partition queries
- `escalation`: invalid plan or policy stop

Human review uses LangGraph `interrupt`. Resume happens only through the reviewer decision API.

A is the nearest valid single-worker treatment in the current graph: one evidence researcher, then the same assessor/verifier/review envelope as B/C/D. It is not a single consolidated model call that replaces every role.
