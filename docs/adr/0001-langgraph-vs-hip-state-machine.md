# ADR 0001: LangGraph controller versus HIP plain state machine

## Status

Accepted

## Context

HIP ADR 0012 rejected LangGraph for HIP's short teaching workflow. EvidenceOps needs fan-out, checkpoints, and human-review interrupts.

## Decision

EvidenceOps uses one LangGraph `StateGraph` 1.3.6. The coordinator retains control. This does not change HIP.

## Consequences

Graph complexity is justified by interrupts and parallel specialists. HIP remains a retrieval service.
