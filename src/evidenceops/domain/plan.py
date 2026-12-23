"""Typed execution plan proposed by routing and validated before any role runs."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from evidenceops.domain.roles import RoleId


class PlanValidationError(ValueError):
    """Raised when a plan is cyclic, unregistered, or outside the budget envelope."""


class PlanSubtask(BaseModel):
    """One bounded unit of specialist work."""

    model_config = ConfigDict(extra="forbid")

    id: str
    role: RoleId
    query: str = ""
    depends_on: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    budget: dict[str, int] = Field(default_factory=dict)


class ExecutionPlan(BaseModel):
    """Route, roles, dependencies, and limits. Variant is process config, not a user field."""

    model_config = ConfigDict(extra="forbid")

    route: Literal["simple", "standard", "complex", "escalation"]
    reason: str
    roles: list[RoleId]
    subtasks: list[PlanSubtask]
    max_concurrency: int = 3
    revision_limit: int = 2
    variant: Literal["A", "A0", "B", "C", "D"] = "C"
    skipped_roles: dict[str, str] = Field(default_factory=dict)
