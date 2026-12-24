# ADR 0002: HTTP adapters and ignored HIP answer

## Status

Accepted

## Decision

Live retrieval prefers HIP `POST /retrieve`, maps `citations[]`, and never uses a generated answer. If an older HIP returns 404 on `/retrieve`, the adapter falls back to `POST /ask`, maps `citations[]`, and discards `answer` and `generator`. Live terminology calls CTKG `POST /normalise` and never invents candidates.

## Consequences

EvidenceOps does not import sibling packages as the default path. A retrieve payload that includes a generated `answer` fails closed.

Live payloads are untrusted. Missing citation `document_id`, `version`, `passage_id` or `quote` fails closed. EvidenceOps does not invent `unknown` provenance.

Claim reviews send `claim_text` to HIP. The meta-review question is kept as the task instruction. Live HIP `/ask` still abstains on that instruction with `weak_support`. Live `/retrieve` returns fused passages for that wording; ranking is not a claim assessment.
