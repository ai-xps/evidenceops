"""Engine and session factory."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from evidenceops.persistence.models import Base

_ENGINE: Engine | None = None
_SESSION: sessionmaker[Session] | None = None


@event.listens_for(Session, "after_flush_postexec")
def _persist_pending_model_calls(session: Session, _flush_context: object) -> None:
    """Attach model-call rows that were deferred because a flush was already active."""

    pending = session.info.pop("pending_model_calls", [])
    for row in pending:
        session.add(row)


def make_engine(url: str) -> Engine:
    kwargs: dict = {"future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
    return create_engine(url, **kwargs)


def init_engine(url: str) -> Engine:
    global _ENGINE, _SESSION
    _ENGINE = make_engine(url)
    _SESSION = sessionmaker(_ENGINE, expire_on_commit=False, future=True)
    return _ENGINE


def get_engine() -> Engine:
    if _ENGINE is None:
        raise RuntimeError("database engine is not initialised")
    return _ENGINE


def create_schema() -> None:
    Base.metadata.create_all(get_engine())


@contextmanager
def session_scope() -> Iterator[Session]:
    if _SESSION is None:
        raise RuntimeError("database session is not initialised")
    session = _SESSION()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
