"""Provider-neutral model runtime contract tests. Fake provider is not a genuine model run."""

from __future__ import annotations

import os

from pydantic import ValidationError

from evidenceops.config import Settings
from evidenceops.domain.contracts import ClaimAssessment, EvidenceItem
from evidenceops.integrations.model_assessor import ModelClaimAssessor
from evidenceops.models.factory import build_provider
from evidenceops.models.fake import FakeModelProvider
from evidenceops.models.provider import ModelProviderError
from evidenceops.models.schemas import ModelClaimAssessment, QueryProposal


def test_schema_rejects_extra_fields() -> None:
    try:
        QueryProposal.model_validate({"query": "chest pain", "reason": "x", "shell": "rm"})
        raise AssertionError("expected extra field rejection")
    except ValidationError:
        pass


def test_invented_evidence_ids_fail_closed() -> None:
    provider = FakeModelProvider(
        scripted={
            "claim_assessor": {
                "claim_id": "C-17",
                "status": "contradicted",
                "supporting_evidence_ids": [],
                "contradicting_evidence_ids": ["invented-id"],
                "missing_evidence": [],
                "rationale": "forged citation",
                "uncertainty": "low",
                "limitations": [],
                "implementation": "fake_contract",
            }
        }
    )
    assessor = ModelClaimAssessor(provider)
    evidence = [
        EvidenceItem(
            evidence_id="real-1",
            source_id="northmere-acs-chest-pain",
            source_version="1",
            passage_id="p1",
            section="findings",
            excerpt="Chest pain is a finding, not a descendant of acute coronary syndrome.",
            locator="p1",
            retrieved_at="2026-12-23T00:00:00Z",
            retrieval_config_hash="v1",
        )
    ]
    try:
        assessor.assess(claim_id="C-17", claim_text="Chest pain is a descendant of acute coronary syndrome.", evidence=evidence, terminology=None)
        raise AssertionError("invented citation must fail closed")
    except ModelProviderError as exc:
        assert exc.category == "invented_evidence_id"


def test_missing_native_provider_fails_closed() -> None:
    settings = Settings(
        evidenceops_worker_mode="native_model",
        evidenceops_model_provider="",
        evidenceops_model_name="",
    )
    try:
        build_provider(settings)
        raise AssertionError("missing provider must fail closed")
    except ModelProviderError as exc:
        assert exc.category == "missing_credentials"


def test_provider_timeout_fails_closed() -> None:
    provider = FakeModelProvider(error="timeout")
    assessor = ModelClaimAssessor(provider)
    try:
        assessor.assess(claim_id="C-17", claim_text="x", evidence=[], terminology=None)
        raise AssertionError("timeout must fail closed")
    except ModelProviderError as exc:
        assert exc.category == "timeout"


def test_mock_mode_has_no_provider() -> None:
    settings = Settings(evidenceops_worker_mode="offline_mock")
    assert build_provider(settings) is None


def test_claim_assessment_rejects_invalid_status() -> None:
    try:
        ModelClaimAssessment.model_validate(
            {
                "claim_id": "C-17",
                "status": "definitely_true",
                "rationale": "no",
                "uncertainty": "low",
            }
        )
        raise AssertionError("invalid enum must fail")
    except ValidationError:
        pass


def test_offline_settings_ignore_model_env_by_default() -> None:
    assert os.environ.get("EVIDENCEOPS_WORKER_MODE", "offline_mock") in {"offline_mock", ""}
    assessment = ClaimAssessment(
        claim_id="C-17",
        status="contradicted",
        rationale="reference",
        uncertainty="low",
    )
    assert assessment.implementation == "reference_synthetic"
