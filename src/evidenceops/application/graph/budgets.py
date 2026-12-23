"""Per-role and global budgets. Verification and finalise are reserved first."""

from __future__ import annotations

from dataclasses import dataclass, field

ROLE_TOOL_BUDGETS = {
    "evidence_researcher": 8,
    "terminology_analyst": 4,
    "claim_assessor": 2,
    "independent_verifier": 2,
    "coordinator": 4,
}


@dataclass
class Budget:
    wall_clock_seconds: int = 60
    max_tool_calls: int = 20
    revision_limit: int = 2
    max_concurrency: int = 3
    tool_calls_used: int = 0
    revisions_used: int = 0
    per_role_used: dict[str, int] = field(default_factory=dict)
    reserved_for_verify_and_finalise: int = 4

    def remaining_tool_calls(self) -> int:
        return self.max_tool_calls - self.tool_calls_used

    def can_spend(self, role: str, optional: bool = False) -> bool:
        remaining = self.remaining_tool_calls()
        if optional and remaining <= self.reserved_for_verify_and_finalise:
            return False
        role_used = self.per_role_used.get(role, 0)
        role_limit = ROLE_TOOL_BUDGETS.get(role, 2)
        return remaining > 0 and role_used < role_limit

    def spend(self, role: str) -> None:
        if not self.can_spend(role):
            raise RuntimeError("budget exhausted")
        self.tool_calls_used += 1
        self.per_role_used[role] = self.per_role_used.get(role, 0) + 1

    def as_dict(self) -> dict[str, int]:
        return {
            "wall_clock_seconds": self.wall_clock_seconds,
            "max_tool_calls": self.max_tool_calls,
            "revision_limit": self.revision_limit,
            "max_concurrency": self.max_concurrency,
            "tool_calls_used": self.tool_calls_used,
            "revisions_used": self.revisions_used,
        }

    def persist_dict(self) -> dict[str, int | dict[str, int]]:
        payload: dict[str, int | dict[str, int]] = dict(self.as_dict())
        payload["per_role_used"] = dict(self.per_role_used)
        payload["reserved_for_verify_and_finalise"] = self.reserved_for_verify_and_finalise
        return payload

    @classmethod
    def from_dict(cls, data: dict | None, **defaults: int) -> Budget:
        """Restore a paused budget so resume cannot reset the original allowance."""

        payload = data or {}
        budget = cls(
            wall_clock_seconds=int(payload.get("wall_clock_seconds") or defaults.get("wall_clock_seconds") or 60),
            max_tool_calls=int(payload.get("max_tool_calls") or defaults.get("max_tool_calls") or 20),
            revision_limit=int(payload.get("revision_limit") or defaults.get("revision_limit") or 2),
            max_concurrency=int(payload.get("max_concurrency") or defaults.get("max_concurrency") or 3),
        )
        budget.tool_calls_used = int(payload.get("tool_calls_used") or 0)
        budget.revisions_used = int(payload.get("revisions_used") or 0)
        budget.per_role_used = dict(payload.get("per_role_used") or {})
        budget.reserved_for_verify_and_finalise = int(
            payload.get("reserved_for_verify_and_finalise") or budget.reserved_for_verify_and_finalise
        )
        return budget
