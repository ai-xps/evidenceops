# ADR 0004: Local auth and 404 tenancy

## Status

Accepted

## Decision

`EVIDENCEOPS_AUTH_MODE=local`. Unauthenticated requests return 401. Cross-tenant or cross-owner task reads return 404 with body `{"detail":"task not found"}`.

## Consequences

Tests cover both 401 and 404. Disabled auth is forbidden.
