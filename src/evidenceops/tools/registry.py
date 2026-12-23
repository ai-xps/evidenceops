"""Static tool registry. Unknown tools never reach an executor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FORBIDDEN_TOOLS = frozenset(
    {
        "shell",
        "terminal",
        "fetch_url",
        "delete_evidence",
        "modify_evidence",
        "grant_permission",
        "approve_clinical",
        "terraform_apply",
        "deploy",
    }
)


@dataclass(frozen=True)
class ToolSpec:
    """Capability metadata for one registered tool."""

    tool_id: str
    version: str
    read_only: bool
    idempotent: bool
    timeout_seconds: float
    max_retries: int
    allowed_roles: frozenset[str]
    risk: Literal["low", "medium"]
    approval_required: bool = False


REGISTRY: dict[str, ToolSpec] = {
    "search_evidence": ToolSpec(
        tool_id="search_evidence",
        version="v1",
        read_only=True,
        idempotent=True,
        timeout_seconds=10,
        max_retries=2,
        allowed_roles=frozenset({"coordinator", "evidence_researcher"}),
        risk="low",
    ),
    "resolve_terminology": ToolSpec(
        tool_id="resolve_terminology",
        version="v1",
        read_only=True,
        idempotent=True,
        timeout_seconds=5,
        max_retries=2,
        allowed_roles=frozenset({"coordinator", "terminology_analyst"}),
        risk="low",
    ),
    "assess_claim_support": ToolSpec(
        tool_id="assess_claim_support",
        version="v1",
        read_only=True,
        idempotent=True,
        timeout_seconds=10,
        max_retries=1,
        allowed_roles=frozenset({"claim_assessor"}),
        risk="low",
    ),
    "create_review_request": ToolSpec(
        tool_id="create_review_request",
        version="v1",
        read_only=False,
        idempotent=True,
        timeout_seconds=5,
        max_retries=0,
        allowed_roles=frozenset({"coordinator"}),
        risk="medium",
    ),
}


def get_tool(tool_id: str) -> ToolSpec | None:
    """Return the registered spec, or None if the tool is unknown or forbidden."""

    if tool_id in FORBIDDEN_TOOLS:
        return None
    return REGISTRY.get(tool_id)
