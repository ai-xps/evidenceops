"""Shared graph state. Large excerpts live in persistence, not in this object."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class GraphState(TypedDict, total=False):
    task_id: str
    execution_id: str
    tenant_id: str
    owner_id: str
    request: dict[str, Any]
    plan: dict[str, Any]
    route: str
    variant: str
    evidence_ids: Annotated[list[str], operator.add]
    terminology_ids: Annotated[list[str], operator.add]
    assessment_id: str
    assessment: dict[str, Any]
    verifier: dict[str, Any]
    revision_count: int
    review_id: str
    budget: dict[str, int]
    errors: Annotated[list[str], operator.add]
    outcome: str
    roles_invoked: Annotated[list[str], operator.add]
    parallel_groups: list[list[str]]
    skipped_roles: dict[str, str]
    query: str
    subtask_id: str
    force_verifier_defect: bool
    inject: bool
    reviewer_disposition: dict[str, Any]
    requested_information: str
    owner_information: str
    information_rerun: bool
    information_rerun_done: bool
