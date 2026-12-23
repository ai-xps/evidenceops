"""FastAPI dependencies for sessions, auth, and services."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from evidenceops.api.auth import Principal, require_principal
from evidenceops.application.reviews import ReviewService
from evidenceops.application.tasks import TaskService
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import session_scope

_TASKS: TaskService | None = None


def get_task_service() -> TaskService:
    global _TASKS
    if _TASKS is None:
        _TASKS = TaskService()
    return _TASKS


def reset_task_service() -> None:
    global _TASKS
    _TASKS = None


def get_review_service(tasks: TaskService = Depends(get_task_service)) -> ReviewService:
    return ReviewService(tasks)


def get_session() -> Iterator[Session]:
    with session_scope() as session:
        yield session


def get_repo(session: Session = Depends(get_session)) -> Repository:
    return Repository(session)


def get_principal(principal: Principal = Depends(require_principal)) -> Principal:
    return principal


def require_reviewer(principal: Principal = Depends(get_principal)) -> Principal:
    if not principal.is_reviewer:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="reviewer role required")
    return principal


def idempotency_header(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> str:
    if not idempotency_key:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Idempotency-Key required")
    return idempotency_key
