# Expert Health Systems — EvidenceOps pointer

This repository remains the only supervisor for later Expert Health Systems orchestration. It is not a new EHS application.

Canonical programme folder: [ai-engineering-bridge `programmes/expert-health-systems`](https://github.com/ai-xps/ai-engineering-bridge/tree/main/programmes/expert-health-systems).

## Role in the first slice

- G2 is a deterministic CTKG + HIP trace. EvidenceOps integration waits until that trace exists.
- Default mode stays mock. Live HIP prefers `POST /retrieve`.
- One LangGraph supervisor owns routing, policy, checkpoints, and human review.
- Native A/B/C/D quality remains 21/96. That scoreboard is not an EHS pass.

G2 code has not started. Teaching only. Not clinically validated.
