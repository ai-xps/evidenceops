"""Deterministic synthetic claim assessor. It cannot fetch new evidence."""

from __future__ import annotations

from evidenceops.domain.contracts import ClaimAssessment, EvidenceItem, TerminologyResolution


class ReferenceClaimAssessor:
    """Labelled synthetic reference implementation. Not the claim-support lab HTTP service."""

    implementation = "reference_synthetic"

    def assess(
        self,
        *,
        claim_id: str,
        claim_text: str,
        evidence: list[EvidenceItem],
        terminology: TerminologyResolution | None,
    ) -> ClaimAssessment:
        limitations = [
            "reference_synthetic assessor, not a clinical judgement",
            "claim-support lab is not imported in v1",
        ]
        if terminology and terminology.outcome == "abstained":
            limitations.append(f"terminology abstained: {terminology.abstain_reason}")
        if not evidence:
            return ClaimAssessment(
                claim_id=claim_id,
                status="insufficient_evidence",
                missing_evidence=["no retrieved passages"],
                rationale="No stored evidence was available for assessment.",
                uncertainty="high",
                limitations=limitations,
            )

        claim = claim_text.lower()
        excerpts = " ".join(item.excerpt.lower() for item in evidence)
        supporting: list[str] = []
        contradicting: list[str] = []

        descendant_claim = (
            "descendant of acute coronary syndrome" in claim
            and "not a descendant of acute coronary syndrome" not in claim
        )
        # Live HIP quotes can truncate the final word. Keep the ACS descendant denial intact.
        finding_not_descendant = "not a descendant of acute coronary" in excerpts
        finding_claim = "finding, not a descendant" in claim
        troponin_threshold = "troponin threshold" in claim

        if descendant_claim and finding_not_descendant:
            contradicting = [
                item.evidence_id
                for item in evidence
                if "not a descendant of acute coronary" in item.excerpt.lower()
            ]
            status = "contradicted"
            rationale = (
                "The fictional ACS overview states that chest pain is a finding, "
                "not a descendant of acute coronary syndrome."
            )
        elif finding_claim and finding_not_descendant:
            supporting = [
                item.evidence_id
                for item in evidence
                if "not a descendant of acute coronary" in item.excerpt.lower()
            ]
            status = "supported"
            rationale = "The cited ACS overview matches the claim wording."
        elif troponin_threshold:
            status = "insufficient_evidence"
            rationale = "The retrieved fictional note does not state a troponin discharge threshold."
            missing = ["troponin threshold"]
            return ClaimAssessment(
                claim_id=claim_id,
                status="insufficient_evidence",
                supporting_evidence_ids=[],
                contradicting_evidence_ids=[],
                missing_evidence=missing,
                rationale=rationale,
                uncertainty="high",
                limitations=limitations,
            )
        else:
            overlap = [token for token in claim.split() if len(token) > 4 and token in excerpts]
            if len(overlap) >= 3:
                supporting = [evidence[0].evidence_id]
                status = "partially_supported"
                rationale = "Some claim terms appear in retrieved excerpts, without a complete match."
            else:
                status = "insufficient_evidence"
                rationale = "Retrieved excerpts do not support or contradict the claim."

        return ClaimAssessment(
            claim_id=claim_id,
            status=status,  # type: ignore[arg-type]
            supporting_evidence_ids=supporting,
            contradicting_evidence_ids=contradicting,
            missing_evidence=[] if status != "insufficient_evidence" else ["claim support"],
            rationale=rationale,
            uncertainty="low" if status in {"supported", "contradicted"} else "medium",
            limitations=limitations,
        )
