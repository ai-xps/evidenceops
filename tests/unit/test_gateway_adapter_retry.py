"""Malformed adapter payloads must fail closed without retry."""

from __future__ import annotations

from evidenceops.application.graph.budgets import Budget
from evidenceops.integrations.base import AdapterError
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


class _MalformedHip:
    name = "hip"
    mode = "live"

    def search(self, query: str, case_id: str, top_k: int) -> list[object]:
        raise AdapterError("malformed", "HIP citation missing document_id")


def test_malformed_hip_payload_is_not_retried() -> None:
    executor = ToolExecutor(
        hip=_MalformedHip(),
        ctkg=MockCtkgAdapter(),
        assessor=ReferenceClaimAssessor(),
    )
    gateway = PolicyGateway(executor)
    result = gateway.invoke(
        tool_id="search_evidence",
        arguments={"query": "chest pain", "case_id": "SYN-042", "top_k": 3},
        role="evidence_researcher",
        tenant_id="tenant-demo",
        execution_id="exec-malformed",
        budget=Budget(),
    )
    assert result.status == "failed"
    assert result.retry_count == 0
    assert gateway.execution_attempts == 1
    assert "malformed" in (result.error_category or "")
