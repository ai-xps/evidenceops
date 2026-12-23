from evidenceops.application.graph.budgets import Budget
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


def _gateway() -> PolicyGateway:
    executor = ToolExecutor(
        hip=MockHipAdapter(),
        ctkg=MockCtkgAdapter(),
        assessor=ReferenceClaimAssessor(),
    )
    return PolicyGateway(executor)


def test_unknown_tool_never_executes() -> None:
    gateway = _gateway()
    result = gateway.invoke(
        tool_id="shell",
        arguments={"cmd": "ls"},
        role="coordinator",
        tenant_id="tenant-demo",
        execution_id="exec-1",
        budget=Budget(),
    )
    assert result.status == "denied"
    assert gateway.execution_attempts == 0
    assert gateway.executor.executed == []


def test_role_cannot_use_foreign_tool() -> None:
    gateway = _gateway()
    result = gateway.invoke(
        tool_id="assess_claim_support",
        arguments={
            "claim_id": "C-17",
            "claim_text": "x",
            "evidence_ids": [],
        },
        role="evidence_researcher",
        tenant_id="tenant-demo",
        execution_id="exec-1",
        budget=Budget(),
    )
    assert result.status == "denied"
    assert gateway.execution_attempts == 0
