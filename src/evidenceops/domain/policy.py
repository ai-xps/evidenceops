"""Deterministic policy decision recorded for every tool attempt."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class PolicyDecision(BaseModel):
    """Allow or deny, with a reason that is independent of model text."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["allow", "deny"]
    reason: str
    tool_id: str
    role: str
    policy_version: str = "policy-v1"
    correlation_id: str
