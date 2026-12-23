from hypothesis import given
from hypothesis import strategies as st

from evidenceops.application.graph.budgets import Budget
from evidenceops.application.graph.cache import ProvenanceCache
from evidenceops.domain.states import TRANSITIONS, IllegalTransitionError, assert_transition
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


def _gateway() -> PolicyGateway:
    return PolicyGateway(
        ToolExecutor(hip=MockHipAdapter(), ctkg=MockCtkgAdapter(), assessor=ReferenceClaimAssessor())
    )


@given(name=st.text(min_size=1, max_size=40))
def test_unknown_tools_never_execute(name: str) -> None:
    if name in {"search_evidence", "resolve_terminology", "assess_claim_support", "create_review_request"}:
        return
    gateway = _gateway()
    result = gateway.invoke(
        tool_id=name,
        arguments={"query": "chest pain", "case_id": "SYN-042"},
        role="coordinator",
        tenant_id="tenant-demo",
        execution_id="exec-p",
        budget=Budget(),
    )
    assert result.status in {"denied", "invalid"}
    assert gateway.execution_attempts == 0


@given(extra=st.dictionaries(st.text(min_size=1, max_size=8), st.integers(), max_size=3))
def test_extra_fields_never_execute(extra: dict) -> None:
    gateway = _gateway()
    arguments = {"query": "chest pain", "case_id": "SYN-042", "top_k": 2, **extra}
    result = gateway.invoke(
        tool_id="search_evidence",
        arguments=arguments,
        role="evidence_researcher",
        tenant_id="tenant-demo",
        execution_id="exec-p",
        budget=Budget(),
    )
    if extra:
        assert result.status == "invalid"
        assert gateway.execution_attempts == 0


@given(current=st.sampled_from(list(TRANSITIONS)), nxt=st.sampled_from(list(TRANSITIONS)))
def test_illegal_transitions_reject(current: str, nxt: str) -> None:
    if nxt in TRANSITIONS[current]:
        assert_transition(current, nxt)
    else:
        try:
            assert_transition(current, nxt)
            raise AssertionError("illegal transition accepted")
        except IllegalTransitionError:
            pass


def test_cache_keys_do_not_collide_across_tenants() -> None:
    cache = ProvenanceCache()
    left = cache.make_key(tenant_id="a", tool="search_evidence", version="1", query="chest pain", config_hash="v1")
    right = cache.make_key(tenant_id="b", tool="search_evidence", version="1", query="chest pain", config_hash="v1")
    assert left != right
