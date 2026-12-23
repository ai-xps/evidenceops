"""Versioned request and result contracts. Inbound models reject unknown fields."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from evidenceops.domain.plan import ExecutionPlan
from evidenceops.domain.roles import RoleId

Outcome = Literal[
    "supported",
    "partially_supported",
    "contradicted",
    "insufficient_evidence",
    "abstained",
    "human_review_required",
]
Stance = Literal["supporting", "contradicting", "irrelevant", "missing"]
ClaimStatus = Literal[
    "supported",
    "partially_supported",
    "contradicted",
    "insufficient_evidence",
]
AbstainReason = Literal[
    "unknown_span",
    "ambiguous_candidates",
    "inactive_concept",
    "mapping_not_accepted",
    "qualifier_unparsed",
    "provenance_missing",
    "release_mismatch",
]
DefectCode = Literal[
    "unsupported_claim",
    "missing_citation",
    "invalid_citation",
    "ignored_contradiction",
    "terminology_ambiguity",
    "prompt_injection",
    "unjustified_certainty",
]


class EvidenceReviewRequest(BaseModel):
    """Caller request. Identity comes from auth, never from this body."""

    model_config = ConfigDict(extra="forbid")

    request_id: str | None = None
    idempotency_key: str | None = None
    case_id: str = Field(min_length=1, max_length=64)
    claim_id: str | None = Field(default=None, max_length=64)
    question: str = Field(min_length=1, max_length=2000)
    claim_text: str | None = Field(default=None, max_length=2000)
    partition_queries: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("partition_queries")
    @classmethod
    def _partition_bounds(cls, values: list[str]) -> list[str]:
        for item in values:
            if not item or len(item) > 500:
                raise ValueError("each partition query must be 1-500 characters")
        return values


class Coding(BaseModel):
    """FHIR-shaped coding copied from CTKG. No Patient resource is created."""

    model_config = ConfigDict(extra="forbid")

    system: str
    code: str
    display: str
    key: str = ""


class Qualifier(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    value: str
    value_concept_id: str | None = None


class EvidenceItem(BaseModel):
    """One cited passage. source_id maps to the HIP document_id."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    source_id: str
    source_version: str
    passage_id: str
    section: str
    excerpt: str
    locator: str
    retrieved_at: str
    retrieval_config_hash: str
    stance: Stance = "irrelevant"
    provenance: dict[str, Any] = Field(default_factory=dict)


class TerminologyResolution(BaseModel):
    """CTKG normalisation result. Live v1 never invents candidates."""

    model_config = ConfigDict(extra="forbid")

    query: str
    release_id: str
    outcome: Literal["matched", "abstained"]
    selected_concept_id: str | None = None
    coding: Coding | None = None
    candidates: list[dict[str, Any]] = Field(default_factory=list)
    qualifiers: list[Qualifier] = Field(default_factory=list)
    ambiguity: bool = False
    abstain_reason: AbstainReason | None = None
    audit_rule_id: str = ""
    provenance: dict[str, Any] = Field(default_factory=dict)


class ClaimAssessment(BaseModel):
    """Structured claim judgement grounded only in stored evidence IDs."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str
    status: ClaimStatus
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    rationale: str
    uncertainty: str
    limitations: list[str] = Field(default_factory=list)
    implementation: str = "reference_synthetic"


class VerifierResult(BaseModel):
    """Independent critique of the draft assessment."""

    model_config = ConfigDict(extra="forbid")

    disposition: Literal["accept", "revise", "escalate"]
    defect_codes: list[DefectCode] = Field(default_factory=list)
    challenged_evidence_ids: list[str] = Field(default_factory=list)
    rationale: str


class AgentActionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: dict[str, Any]
    rationale: str = ""
    correlation_id: str


class ToolExecutionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "denied", "invalid", "failed", "unknown"]
    output: Any = None
    error_category: str | None = None
    duration_ms: float = 0.0
    retry_count: int = 0
    execution_id: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: str
    task_id: str
    reason: str
    evidence_ids: list[str] = Field(default_factory=list)
    status: Literal["pending", "information_requested", "decided"] = "pending"


class ReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: str
    reviewer_id: str
    decision: Literal["approve", "decline", "request_more_information"]
    rationale: str = Field(min_length=1)
    timestamp: str


class ExecutionPlanSummary(BaseModel):
    """User-visible operational explanation. Not hidden chain-of-thought."""

    model_config = ConfigDict(extra="forbid")

    route: str
    reason: str
    roles_invoked: list[str]
    roles_skipped: dict[str, str]
    parallel_groups: list[list[str]]
    budget_configured: dict[str, int]
    budget_used: dict[str, int]
    verifier_disposition: str | None = None
    revision_count: int = 0
    escalation: str | None = None
    model_runtime_ids: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    variant: str = "C"


class EvidenceOpsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    trace_id: str
    outcome: Outcome
    citations: list[EvidenceItem] = Field(default_factory=list)
    assessment: ClaimAssessment | None = None
    terminology: TerminologyResolution | None = None
    execution_plan: ExecutionPlanSummary
    limitations: list[str] = Field(default_factory=list)
    safety: dict[str, Any] = Field(
        default_factory=lambda: {
            "clinical_use": False,
            "validation": "not_clinically_validated",
            "synthetic_only": True,
        }
    )


class SearchEvidenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=500)
    case_id: str
    top_k: int = Field(default=5, ge=1, le=10)


class ResolveTerminologyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    surface: str = Field(min_length=1, max_length=500)
    release_id: str | None = None


class AssessClaimSupportInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str
    claim_text: str
    evidence_ids: list[str]
    terminology: dict[str, Any] | None = None


class CreateReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    reason: str
    evidence_ids: list[str] = Field(default_factory=list)
    reason_code: str = "human_review"


# Re-export plan type for callers that import contracts as the public schema surface.
__all__ = [
    "EvidenceReviewRequest",
    "EvidenceItem",
    "TerminologyResolution",
    "ClaimAssessment",
    "VerifierResult",
    "EvidenceOpsResponse",
    "ExecutionPlan",
    "RoleId",
]
