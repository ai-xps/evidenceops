from evidenceops.agents.hermes import HermesAdapter
from evidenceops.domain.roles import RoleRequest


def test_hermes_blocked_is_not_a_pass() -> None:
    result = HermesAdapter().run(
        RoleRequest(
            task_id="t",
            execution_id="e",
            role="evidence_researcher",
            allowed_tools=["search_evidence"],
        )
    )
    assert result.status == "failed"
    assert result.payload["blocked"] is True
