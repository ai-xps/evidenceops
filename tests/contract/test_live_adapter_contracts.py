"""Contract tests for live HIP and CTKG payload mapping. No network required."""

from __future__ import annotations

import pytest

from evidenceops.integrations.base import AdapterError
from evidenceops.integrations.ctkg import _map_normalise
from evidenceops.integrations.hip import map_hip_ask_response, map_hip_retrieve_response


def _citation(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "passage_id": "p1",
        "document_id": "northmere-acs-chest-pain",
        "version": "1",
        "section": "ACS overview",
        "quote": "Chest pain is a finding, not a descendant of acute coronary syndrome.",
    }
    payload.update(overrides)
    return payload


def test_hip_answered_citations_keep_source_version_and_ignore_answer() -> None:
    items = map_hip_ask_response(
        {
            "request_id": "req-1",
            "outcome": "answered",
            "answer": "this must not become claim truth",
            "citations": [_citation()],
            "retrieval": {"fused_ids": ["p1"]},
        },
        case_id="SYN-042",
        top_k=5,
    )
    assert len(items) == 1
    assert items[0].source_id == "northmere-acs-chest-pain"
    assert items[0].source_version == "1"
    assert items[0].passage_id == "p1"
    assert items[0].retrieved_at.endswith("Z")
    assert items[0].provenance["hip_answer_ignored"] is True
    assert "this must not become claim truth" not in items[0].excerpt


def test_hip_abstained_returns_no_citations() -> None:
    items = map_hip_ask_response(
        {"outcome": "abstained", "citations": [_citation()], "answer": "ignored"},
        case_id="SYN-042",
        top_k=5,
    )
    assert items == []


def test_hip_missing_document_id_fails_closed() -> None:
    citation = _citation()
    del citation["document_id"]
    with pytest.raises(AdapterError) as exc:
        map_hip_ask_response(
            {"outcome": "answered", "citations": [citation]},
            case_id="SYN-042",
            top_k=5,
        )
    assert exc.value.category == "malformed"


def test_hip_unknown_outcome_fails_closed() -> None:
    with pytest.raises(AdapterError) as exc:
        map_hip_ask_response({"outcome": "maybe", "citations": []}, case_id="SYN-042", top_k=5)
    assert exc.value.category == "malformed"


def test_hip_non_object_payload_fails_closed() -> None:
    with pytest.raises(AdapterError) as exc:
        map_hip_ask_response(["not", "an", "object"], case_id="SYN-042", top_k=5)
    assert exc.value.category == "malformed"


def test_hip_retrieve_maps_citations_without_an_answer() -> None:
    items = map_hip_retrieve_response(
        {
            "request_id": "req-retrieve",
            "outcome": "retrieved",
            "citations": [_citation()],
            "retrieval": {"fused_ids": ["p1"]},
        },
        case_id="SYN-042",
        top_k=5,
    )
    assert len(items) == 1
    assert items[0].source_version == "1"
    assert items[0].provenance["hip_route"] == "retrieve"
    assert items[0].retrieval_config_hash == "hip-retrieve-v1"


def test_hip_retrieve_rejects_generated_answer() -> None:
    with pytest.raises(AdapterError) as exc:
        map_hip_retrieve_response(
            {
                "outcome": "retrieved",
                "answer": "this must not appear",
                "citations": [_citation()],
            },
            case_id="SYN-042",
            top_k=5,
        )
    assert exc.value.category == "malformed"


def test_hip_retrieve_empty_returns_no_citations() -> None:
    items = map_hip_retrieve_response(
        {"outcome": "empty", "citations": [_citation()]},
        case_id="SYN-042",
        top_k=5,
    )
    assert items == []


def test_ctkg_matched_payload_maps_without_inventing_candidates() -> None:
    mapped = _map_normalise(
        "chest pain",
        {
            "outcome": "matched",
            "coding": {
                "system": "https://clinical-term-kg.local/fhir/CodeSystem/synthetic-acs",
                "code": "CTKG-ACS-0010",
                "display": "Chest pain",
                "key": "chest-pain",
            },
            "release_id": "synthetic-acs-2026.12.1",
            "audit_rule_id": "rule:normalise-v1",
            "safety": {"clinical_use": False},
        },
        "http_ctkg",
    )
    assert mapped.selected_concept_id == "CTKG-ACS-0010"
    assert mapped.candidates == []
    assert mapped.provenance["candidates_invented"] is False


def test_ctkg_matched_without_coding_fails_closed() -> None:
    with pytest.raises(AdapterError) as exc:
        _map_normalise(
            "chest pain",
            {"outcome": "matched", "release_id": "synthetic-acs-2026.12.1"},
            "http_ctkg",
        )
    assert exc.value.category == "malformed"


def test_ctkg_missing_release_id_fails_closed() -> None:
    with pytest.raises(AdapterError) as exc:
        _map_normalise("chest pain", {"outcome": "abstained"}, "http_ctkg")
    assert exc.value.category == "malformed"


def test_ctkg_requested_release_mismatch_abstains() -> None:
    mapped = _map_normalise(
        "chest pain",
        {
            "outcome": "matched",
            "coding": {
                "system": "https://clinical-term-kg.local/fhir/CodeSystem/synthetic-acs",
                "code": "CTKG-ACS-0010",
                "display": "Chest pain",
                "key": "chest-pain",
            },
            "release_id": "synthetic-acs-2026.12.1",
        },
        "http_ctkg",
        requested_release_id="synthetic-acs-1999.01.1",
    )
    assert mapped.outcome == "abstained"
    assert mapped.abstain_reason == "release_mismatch"
    assert mapped.selected_concept_id is None
