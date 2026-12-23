# ADR 0005: OpenTelemetry traces

## Status

Accepted

## Decision

API, graph, role, and tool work can emit OpenTelemetry spans. Console export is opt-in through `EVIDENCEOPS_TRACE_CONSOLE=1` so local demos stay readable.

Cost fields distinguish measured usage from estimates. Offline mock runs have no provider invoice.
