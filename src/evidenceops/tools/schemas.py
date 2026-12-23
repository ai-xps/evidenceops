"""Input and output models for the four registered v1 tools."""

from evidenceops.domain.contracts import (
    AssessClaimSupportInput,
    ClaimAssessment,
    CreateReviewInput,
    EvidenceItem,
    ResolveTerminologyInput,
    SearchEvidenceInput,
    TerminologyResolution,
)

TOOL_INPUT_MODELS = {
    "search_evidence": SearchEvidenceInput,
    "resolve_terminology": ResolveTerminologyInput,
    "assess_claim_support": AssessClaimSupportInput,
    "create_review_request": CreateReviewInput,
}

TOOL_OUTPUT_MODELS = {
    "search_evidence": EvidenceItem,
    "resolve_terminology": TerminologyResolution,
    "assess_claim_support": ClaimAssessment,
}
