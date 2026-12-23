"""LangGraph checkpointer wiring. Memory is the local default; Postgres is optional."""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import InMemorySaver

from evidenceops.config import Settings


def build_checkpointer(settings: Settings) -> Any:
    """Return a checkpointer. PostgresSaver is used only when explicitly configured."""

    if settings.evidenceops_checkpointer != "postgres":
        return InMemorySaver()
    if not settings.evidenceops_database_url.startswith("postgresql"):
        raise RuntimeError("postgres checkpointer requires a PostgreSQL database URL")
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg import Connection
    from psycopg.rows import dict_row

    url = settings.evidenceops_database_url.replace("postgresql+psycopg://", "postgresql://")
    # from_conn_string is a context manager. Keep the connection open for the process lifetime.
    conn = Connection.connect(url, autocommit=True, prepare_threshold=0, row_factory=dict_row)
    saver = PostgresSaver(conn)
    saver.setup()
    return saver
