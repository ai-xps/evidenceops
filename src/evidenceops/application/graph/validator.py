"""Reject invalid plans before any specialist runs."""

from __future__ import annotations

from evidenceops.domain.plan import ExecutionPlan, PlanValidationError
from evidenceops.domain.roles import REGISTERED_ROLES, ROLE_TOOLS
from evidenceops.tools.registry import REGISTRY


def _has_cycle(plan: ExecutionPlan) -> bool:
    graph = {item.id: list(item.depends_on) for item in plan.subtasks}
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in graph.get(node, []):
            if dep not in graph:
                raise PlanValidationError(f"unknown dependency {dep}")
            if walk(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(walk(node) for node in graph)


def validate_plan(plan: ExecutionPlan, *, max_concurrency: int) -> None:
    if plan.max_concurrency > max_concurrency:
        raise PlanValidationError("concurrency exceeds configured cap")
    if "independent_verifier" in plan.roles and plan.revision_limit > 2:
        raise PlanValidationError("revision limit exceeds policy")
    for role in plan.roles:
        if role not in REGISTERED_ROLES:
            raise PlanValidationError(f"unregistered role {role}")
    seen: set[str] = set()
    for subtask in plan.subtasks:
        if subtask.id in seen:
            raise PlanValidationError("duplicate subtask id")
        seen.add(subtask.id)
        if subtask.role not in REGISTERED_ROLES:
            raise PlanValidationError(f"unregistered role {subtask.role}")
        allowed = ROLE_TOOLS[subtask.role]
        for tool in subtask.tools:
            if tool not in REGISTRY:
                raise PlanValidationError(f"unregistered tool {tool}")
            if tool not in allowed:
                raise PlanValidationError(f"role {subtask.role} cannot use {tool}")
    if _has_cycle(plan):
        raise PlanValidationError("cyclic plan")
    if plan.route in {"standard", "complex"} and plan.variant != "A0":
        if "independent_verifier" not in plan.roles:
            raise PlanValidationError("verifier budget reservation missing")
