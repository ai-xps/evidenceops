from pydantic import ValidationError

from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.domain.states import IllegalTransitionError, assert_transition


def test_request_rejects_unknown_fields() -> None:
    try:
        EvidenceReviewRequest.model_validate(
            {"case_id": "SYN-042", "question": "What is chest pain?", "tenant_id": "x"}
        )
        raise AssertionError("expected validation error")
    except ValidationError:
        pass


def test_legal_transition() -> None:
    assert_transition("submitted", "queued")


def test_illegal_transition() -> None:
    try:
        assert_transition("completed", "running")
        raise AssertionError("expected illegal transition")
    except IllegalTransitionError:
        pass
