"""Strict structured outputs for model-backed roles."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from evidenceops.domain.contracts import ClaimAssessment, VerifierResult


class QueryProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=500)
    reason: str = ""


class SurfaceProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    surface: str = Field(min_length=1, max_length=500)
    reason: str = ""


class ModelClaimAssessment(ClaimAssessment):
    model_config = ConfigDict(extra="forbid")


class ModelVerifierResult(VerifierResult):
    model_config = ConfigDict(extra="forbid")
