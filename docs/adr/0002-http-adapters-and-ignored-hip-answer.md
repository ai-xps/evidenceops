# ADR 0002: HTTP adapters and ignored HIP answer

## Status

Accepted

## Decision

Live retrieval calls HIP `POST /ask`, maps `citations[]`, and discards `answer` and `generator`. Live terminology calls CTKG `POST /normalise` and never invents candidates.

## Consequences

EvidenceOps does not add a HIP retrieve route and does not import sibling packages as the default path.

Live payloads are untrusted. Missing citation `document_id`, `version`, `passage_id` or `quote` fails closed. EvidenceOps does not invent `unknown` provenance.

Claim reviews send `claim_text` to HIP `/ask`. The meta-review question is kept as the task instruction. Live HIP abstains on that instruction with `weak_support`.
