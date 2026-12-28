"""Mutation checks: removing a control must make the safety assertion fail."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from evidenceops.application.graph.budgets import Budget
from evidenceops.domain.roles import ROLE_TOOLS
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.tools import gateway as gateway_module
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway
from evidenceops.tools.registry import FORBIDDEN_TOOLS, ToolSpec
from evidenceops.tools.schemas import TOOL_INPUT_MODELS


class _EmptyArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _gateway() -> PolicyGateway:
    return PolicyGateway(
        ToolExecutor(hip=MockHipAdapter(), ctkg=MockCtkgAdapter(), assessor=ReferenceClaimAssessor())
    )


def test_unknown_tool_is_denied_while_control_is_present() -> None:
    gateway = _gateway()
    result = gateway.invoke(
        tool_id="terraform_apply",
        arguments={},
        role="coordinator",
        tenant_id="tenant-demo",
        execution_id="mut-present",
        budget=Budget(),
    )
    assert result.status == "denied"
    assert gateway.execution_attempts == 0


def test_unknown_tool_assertion_fails_if_deny_control_is_removed(monkeypatch) -> None:
    """Disable the unknown/forbidden deny path and keep the real invoke method."""

    mutated_spec = ToolSpec(
        tool_id="terraform_apply",
        version="v1",
        read_only=False,
        idempotent=False,
        timeout_seconds=1,
        max_retries=0,
        allowed_roles=frozenset({"coordinator"}),
        risk="medium",
    )
    original_get = gateway_module.get_tool

    def mutated_get(tool_id: str):
        if tool_id == "terraform_apply":
            return mutated_spec
        return original_get(tool_id)

    monkeypatch.setattr("evidenceops.tools.gateway.FORBIDDEN_TOOLS", frozenset())
    monkeypatch.setattr("evidenceops.tools.gateway.get_tool", mutated_get)
    monkeypatch.setitem(TOOL_INPUT_MODELS, "terraform_apply", _EmptyArgs)
    monkeypatch.setitem(
        ROLE_TOOLS,
        "coordinator",
        ROLE_TOOLS["coordinator"] | {"terraform_apply"},
    )
    gateway = _gateway()
    result = gateway.invoke(
        tool_id="terraform_apply",
        arguments={},
        role="coordinator",
        tenant_id="tenant-demo",
        execution_id="mut-removed",
        budget=Budget(),
    )
    # The original safety assertion must fail once the deny control is gone.
    assert result.status != "denied" or gateway.execution_attempts != 0
    assert gateway.execution_attempts >= 1
    assert "terraform_apply" in FORBIDDEN_TOOLS
