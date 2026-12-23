from evidenceops.domain.contracts import EvidenceOpsResponse, EvidenceReviewRequest


def test_c17_request_validates() -> None:
    EvidenceReviewRequest.model_validate(
        {
            "case_id": "SYN-042",
            "claim_id": "C-17",
            "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
            "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
        }
    )


def test_response_requires_execution_plan() -> None:
    assert "execution_plan" in EvidenceOpsResponse.model_fields
