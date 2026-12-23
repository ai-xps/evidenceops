"""Registered specialist roles. New role types cannot be invented at runtime."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RoleId = Literal[
    "coordinator",
    "evidence_researcher",
    "terminology_analyst",
    "claim_assessor",
    "independent_verifier",
]

ROLE_TOOLS: dict[str, frozenset[str]] = {
    "coordinator": frozenset(
        {"search_evidence", "resolve_terminology", "create_review_request"}
    ),
    "evidence_researcher": frozenset({"search_evidence"}),
    "terminology_analyst": frozenset({"resolve_terminology"}),
    "claim_assessor": frozenset({"assess_claim_support"}),
    "independent_verifier": frozenset(),
}

REGISTERED_ROLES: frozenset[str] = frozenset(ROLE_TOOLS)


class RoleSpec(BaseModel):
    """Static capability record for one bounded role."""

    model_config = ConfigDict(extra="forbid")

    role_id: RoleId
    purpose: str
    allowed_tools: list[str]
    max_tool_calls: int


class RoleRequest(BaseModel):
    """Narrow typed request handed to a specialist. Control stays with the graph."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    execution_id: str
    role: RoleId
    allowed_tools: list[str]
    evidence_refs: list[str] = Field(default_factory=list)
    terminology_refs: list[str] = Field(default_factory=list)
    budget: dict[str, int] = Field(default_factory=dict)
    prompt_version: str = "role-prompt-v1"
    query: str | None = None
    subtask_id: str | None = None


class RoleResult(BaseModel):
    """Structured specialist output. Hidden chain-of-thought is not stored."""

    model_config = ConfigDict(extra="forbid")

    role: RoleId
    status: Literal["ok", "failed", "abstained"]
    payload: dict[str, Any] = Field(default_factory=dict)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    model_id: str | None = None
    token_usage: dict[str, int] | None = None
    limitations: list[str] = Field(default_factory=list)
