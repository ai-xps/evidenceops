# ADR 0003: Postgres task store and optional checkpoints

## Status

Accepted

## Decision

Task, review, and audit rows are the system of record. LangGraph checkpoints sit beside those tables. Local default checkpointer is memory. Compose Postgres uses host port 5433.

`PostgresSaver.from_conn_string` is a context manager, so EvidenceOps opens a process-lifetime connection instead.
