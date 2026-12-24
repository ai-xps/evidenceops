from evidenceops.domain.contracts import EvidenceItem
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter, _map_normalise
from evidenceops.integrations.hip import HttpHipAdapter, MockHipAdapter
from evidenceops.integrations.mocks.fixtures import DEFAULT_EVIDENCE


def test_mock_hip_returns_citations() -> None:
    items = MockHipAdapter().search("chest pain", "SYN-042", 5)
    assert items
    assert items[0].source_id == "northmere-acs-chest-pain"
    assert items[0].provenance["hip_answer_ignored"] is True


def test_ctkg_never_invents_candidates() -> None:
    result = MockCtkgAdapter().resolve("chest pain ???")
    assert result.outcome == "abstained"
    assert result.candidates == []
    assert result.selected_concept_id is None


def test_live_mapping_candidates_empty() -> None:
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
    )
    assert mapped.candidates == []
    assert mapped.selected_concept_id == "CTKG-ACS-0010"


def test_reference_assessor_contradicts_c17() -> None:
    evidence = [EvidenceItem.model_validate({**DEFAULT_EVIDENCE[0], "stance": "contradicting"})]
    result = ReferenceClaimAssessor().assess(
        claim_id="C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
        evidence=evidence,
        terminology=None,
    )
    assert result.status == "contradicted"
    assert result.implementation == "reference_synthetic"


def test_reference_assessor_accepts_truncated_live_hip_quote() -> None:
    evidence = [
        EvidenceItem.model_validate(
            {
                **DEFAULT_EVIDENCE[0],
                "excerpt": (
                    "In this fictional teaching note, acute coronary syndrome is a parent disorder label. "
                    "Chest pain is a finding, not a descendant of acute coronary "
                ),
                "stance": "contradicting",
            }
        )
    ]
    result = ReferenceClaimAssessor().assess(
        claim_id="C-17",
        claim_text="Chest pain is a descendant of acute coronary syndrome.",
        evidence=evidence,
        terminology=None,
    )
    assert result.status == "contradicted"


def test_http_hip_mapping_ignores_answer(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self):
            return {
                "answer": "this must not become claim truth",
                "generator": "extractive",
                "outcome": "answered",
                "citations": [
                    {
                        "passage_id": "p1",
                        "document_id": "northmere-acs-chest-pain",
                        "version": "1",
                        "section": "ACS overview",
                        "quote": "Chest pain is a finding, not a descendant of acute coronary syndrome.",
                    }
                ],
                "retrieval": {"fused_ids": ["p1"]},
            }

    def fake_post(url, *args, **kwargs):
        if str(url).endswith("/retrieve"):
            class RetrieveResponse:
                status_code = 404

                def raise_for_status(self) -> None:
                    return None

                def json(self):
                    return {"detail": "Not Found"}

            return RetrieveResponse()
        return FakeResponse()

    monkeypatch.setattr("evidenceops.integrations.hip.httpx.post", fake_post)
    from evidenceops.config import Settings

    items = HttpHipAdapter(Settings()).search("chest pain", "SYN-042", 5)
    assert items[0].excerpt.startswith("Chest pain is a finding")
    assert items[0].provenance["hip_answer_ignored"] is True
    assert items[0].provenance["hip_route"] == "ask"
    assert "this must not become claim truth" not in items[0].excerpt


def test_http_hip_prefers_retrieve_and_rejects_generated_answer(monkeypatch) -> None:
    class RetrieveOk:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self):
            return {
                "outcome": "retrieved",
                "citations": [
                    {
                        "passage_id": "p1",
                        "document_id": "northmere-acs-chest-pain",
                        "version": "1",
                        "section": "ACS overview",
                        "quote": "Chest pain is a finding, not a descendant of acute coronary syndrome.",
                    }
                ],
                "retrieval": {"fused_ids": ["p1"]},
            }

    def fake_post(url, *args, **kwargs):
        if str(url).endswith("/retrieve"):
            return RetrieveOk()
        raise AssertionError("live adapter must not call /ask when /retrieve succeeds")

    monkeypatch.setattr("evidenceops.integrations.hip.httpx.post", fake_post)
    from evidenceops.config import Settings

    items = HttpHipAdapter(Settings()).search("chest pain", "SYN-042", 5)
    assert items[0].provenance["hip_route"] == "retrieve"
    assert items[0].retrieval_config_hash == "hip-retrieve-v1"
