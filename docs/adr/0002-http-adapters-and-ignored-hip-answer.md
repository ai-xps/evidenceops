# ADR 0002: HTTP adapters and ignored HIP answer

## Status

Accepted

## Decision

Live retrieval calls HIP `POST /ask`, maps `citations[]`, and discards `answer` and `generator`. Live terminology calls CTKG `POST /normalise` and never invents candidates.

## Consequences

EvidenceOps does not add a HIP retrieve route and does not import sibling packages as the default path.
