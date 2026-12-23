"""Release-gate checks. Default tests stay mock and provider-free."""

from __future__ import annotations

from evidenceops.agents.hermes import HermesAdapter
from evidenceops.mcp.server import ALLOWED_TOOLS
from evidenceops.models.fake import FakeModelProvider
from evidenceops.models.provider import ModelProviderError
from evidenceops.models.schemas import ModelClaimAssessment
from evidenceops.models.structured import parse_model_json


def test_mcp_allowlist_is_read_only_evidence_tools() -> None:
    assert set(ALLOWED_TOOLS) == {"search_evidence", "resolve_terminology"}
    assert "create_review_request" not in ALLOWED_TOOLS
    assert "terminal" not in ALLOWED_TOOLS


def test_malformed_model_json_fails_closed() -> None:
    try:
        parse_model_json("not json", ModelClaimAssessment)
        raise AssertionError("expected malformed output to fail")
    except ModelProviderError as exc:
        assert exc.category == "malformed"


def test_partial_json_and_extra_keys_fail_closed() -> None:
    try:
        parse_model_json('{"claim_id": "C-17"', ModelClaimAssessment)
        raise AssertionError("expected partial JSON to fail")
    except ModelProviderError:
        pass
    try:
        parse_model_json(
            '{"claim_id":"C-17","status":"contradicted","supporting_evidence_ids":[],'
            '"contradicting_evidence_ids":[],"missing_evidence":[],"rationale":"x",'
            '"uncertainty":"low","limitations":[],"implementation":"x","shell":"no"}',
            ModelClaimAssessment,
        )
        raise AssertionError("expected extra keys to fail")
    except ModelProviderError as exc:
        assert exc.category == "schema_invalid"


def test_fake_provider_is_not_labelled_genuine() -> None:
    provider = FakeModelProvider()
    assert provider.name == "fake"


def test_hermes_install_is_not_a_scoreboard_pass() -> None:
    capability = HermesAdapter().capability()
    assert capability.get("blocked") in {True, False}
    # Isolation or install status is never itself a Hermes quality score.
    assert "score" not in capability
