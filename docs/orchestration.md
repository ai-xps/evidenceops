# Orchestration

One compiled graph serves variants A, B, C, and D.

| Variant | Behaviour |
| --- | --- |
| A | Single evidence worker. Claim scoring happens in `finalise`. Terminology, verifier, and cache are skipped. |
| B | Same specialists as C, but evidence then terminology run sequentially. |
| C | Standard or complex parallel fan-out, assessor, verifier. Default. |
| D | C plus provenance-aware cache and duplicate-query collapse. Model routing stays off in offline mode. |

Routes:

- `simple`: no claim
- `standard`: claim present
- `complex`: at least two partition queries
- `escalation`: invalid plan or policy stop

Human review uses LangGraph `interrupt`. Resume happens only through the reviewer decision API.
