"""Per-invocation handles that must not be stored in graph checkpoints."""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

from evidenceops.application.graph.budgets import Budget
from evidenceops.persistence.repositories import Repository
from evidenceops.tools.gateway import PolicyGateway

REPO: ContextVar[Repository | None] = ContextVar("repo", default=None)
GATEWAY: ContextVar[PolicyGateway | None] = ContextVar("gateway", default=None)
BUDGET: ContextVar[Budget | None] = ContextVar("budget", default=None)
STORE: ContextVar[dict[str, Any]] = ContextVar("store", default={})


def current_repo() -> Repository:
    repo = REPO.get()
    if repo is None:
        raise RuntimeError("repository is not bound")
    return repo


def current_gateway() -> PolicyGateway:
    gateway = GATEWAY.get()
    if gateway is None:
        raise RuntimeError("gateway is not bound")
    return gateway


def current_budget() -> Budget:
    budget = BUDGET.get()
    if budget is None:
        raise RuntimeError("budget is not bound")
    return budget


def bind_invocation(*, repo: Repository, gateway: PolicyGateway, budget: Budget):
    """Bind per-request handles that must not be checkpointed."""

    tokens = (REPO.set(repo), GATEWAY.set(gateway), BUDGET.set(budget))
    return tokens


def reset_invocation(tokens: tuple) -> None:
    REPO.reset(tokens[0])
    GATEWAY.reset(tokens[1])
    BUDGET.reset(tokens[2])
