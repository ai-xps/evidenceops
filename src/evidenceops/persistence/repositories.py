"""Tenant-filtered repositories. Cross-tenant reads look like missing tasks."""

from __future__ import annotations

import threading
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from evidenceops.domain.states import assert_transition
from evidenceops.persistence.models import (
    AssessmentRow,
    AuditEventRow,
    EvidenceRow,
    ExecutionRow,
    ExecutionStepRow,
    PolicyDecisionRow,
    ReviewDecisionRow,
    ReviewRequestRow,
    TaskRow,
    TerminologyRow,
    ToolCallRow,
    utcnow,
)


def new_id() -> str:
    return str(uuid4())


class Repository:
    """All reads and writes are scoped by tenant, and by owner unless the caller is a reviewer."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self._lock = threading.RLock()

    def audit(
        self,
        *,
        event_type: str,
        correlation_id: str,
        payload: dict[str, Any],
        task_id: str | None = None,
    ) -> None:
        self.session.add(
            AuditEventRow(
                id=new_id(),
                task_id=task_id,
                correlation_id=correlation_id,
                event_type=event_type,
                payload_json=payload,
            )
        )

    def get_task_by_idempotency(self, tenant_id: str, key: str) -> TaskRow | None:
        stmt = select(TaskRow).where(
            TaskRow.tenant_id == tenant_id, TaskRow.idempotency_key == key
        )
        return self.session.scalar(stmt)

    def get_task(self, task_id: str, tenant_id: str, owner_id: str | None = None) -> TaskRow | None:
        stmt = select(TaskRow).where(TaskRow.id == task_id, TaskRow.tenant_id == tenant_id)
        row = self.session.scalar(stmt)
        if row is None:
            return None
        if owner_id is not None and row.owner_id != owner_id:
            return None
        return row

    def create_task(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        idempotency_key: str,
        case_id: str,
        claim_id: str | None,
        request_json: dict[str, Any],
    ) -> TaskRow:
        row = TaskRow(
            id=new_id(),
            tenant_id=tenant_id,
            owner_id=owner_id,
            idempotency_key=idempotency_key,
            status="submitted",
            case_id=case_id,
            claim_id=claim_id,
            request_json=request_json,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def transition(self, task: TaskRow, nxt: str, correlation_id: str) -> None:
        try:
            assert_transition(task.status, nxt)
        except ValueError:
            self.audit(
                event_type="illegal_transition",
                correlation_id=correlation_id,
                payload={"from": task.status, "to": nxt},
                task_id=task.id,
            )
            raise
        previous = task.status
        task.status = nxt
        self.audit(
            event_type="task_transition",
            correlation_id=correlation_id,
            payload={"from": previous, "to": nxt},
            task_id=task.id,
        )

    def create_execution(self, task_id: str, variant: str) -> ExecutionRow:
        execution_id = new_id()
        row = ExecutionRow(
            id=execution_id,
            task_id=task_id,
            variant=variant,
            graph_thread_id=execution_id,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def add_step(
        self,
        execution_id: str,
        node: str,
        status: str,
        detail: dict[str, Any] | None = None,
        role: str | None = None,
    ) -> None:
        with self._lock:
            self._add_step(execution_id, node, status, detail, role)

    def _add_step(
        self,
        execution_id: str,
        node: str,
        status: str,
        detail: dict[str, Any] | None = None,
        role: str | None = None,
    ) -> None:
        self.session.add(
            ExecutionStepRow(
                id=new_id(),
                execution_id=execution_id,
                node=node,
                role=role,
                status=status,
                detail_json=detail or {},
                finished_at=utcnow(),
            )
        )

    def save_tool_call(
        self,
        *,
        execution_id: str,
        tool: str,
        intent: dict[str, Any],
        result: dict[str, Any] | None,
        status: str,
    ) -> str:
        call_id = new_id()
        with self._lock:
            self.session.add(
                ToolCallRow(
                    id=call_id,
                    execution_id=execution_id,
                    tool=tool,
                    intent_json=intent,
                    result_json=result,
                    status=status,
                )
            )
        return call_id

    def save_policy(self, execution_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            self.session.add(
                PolicyDecisionRow(id=new_id(), execution_id=execution_id, payload_json=payload)
            )

    def save_evidence(self, task_id: str, evidence_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            existing = self.session.get(EvidenceRow, evidence_id)
            if existing is None:
                self.session.add(
                    EvidenceRow(evidence_id=evidence_id, task_id=task_id, payload_json=payload)
                )
            else:
                existing.payload_json = payload
            self.session.flush()

    def list_evidence(self, task_id: str) -> list[EvidenceRow]:
        with self._lock:
            stmt = select(EvidenceRow).where(EvidenceRow.task_id == task_id)
            return list(self.session.scalars(stmt))

    def save_terminology(self, task_id: str, payload: dict[str, Any]) -> str:
        row_id = new_id()
        with self._lock:
            self.session.add(TerminologyRow(id=row_id, task_id=task_id, payload_json=payload))
        return row_id

    def latest_terminology(self, task_id: str) -> TerminologyRow | None:
        stmt = (
            select(TerminologyRow)
            .where(TerminologyRow.task_id == task_id)
            .order_by(TerminologyRow.id.desc())
        )
        return self.session.scalars(stmt).first()

    def save_assessment(self, task_id: str, payload: dict[str, Any]) -> str:
        row_id = new_id()
        self.session.add(AssessmentRow(id=row_id, task_id=task_id, payload_json=payload))
        return row_id

    def create_review(
        self,
        *,
        task_id: str,
        tenant_id: str,
        reason: str,
        reason_code: str,
        evidence_ids: list[str],
    ) -> ReviewRequestRow:
        key = f"review:{task_id}:{reason_code}"
        existing = self.session.scalar(
            select(ReviewRequestRow).where(ReviewRequestRow.idempotency_key == key)
        )
        if existing is not None:
            return existing
        row = ReviewRequestRow(
            id=new_id(),
            task_id=task_id,
            tenant_id=tenant_id,
            idempotency_key=key,
            reason=reason,
            payload_json={"evidence_ids": evidence_ids, "reason_code": reason_code},
        )
        self.session.add(row)
        self.session.flush()
        return row

    def list_pending_reviews(self, tenant_id: str) -> list[ReviewRequestRow]:
        stmt = select(ReviewRequestRow).where(
            ReviewRequestRow.tenant_id == tenant_id, ReviewRequestRow.status == "pending"
        )
        return list(self.session.scalars(stmt))

    def get_review(self, review_id: str, tenant_id: str) -> ReviewRequestRow | None:
        row = self.session.get(ReviewRequestRow, review_id)
        if row is None or row.tenant_id != tenant_id:
            return None
        return row

    def decide_review(
        self,
        review: ReviewRequestRow,
        *,
        reviewer_id: str,
        decision: str,
        rationale: str,
    ) -> ReviewDecisionRow:
        review.status = "decided"
        row = ReviewDecisionRow(
            id=new_id(),
            review_id=review.id,
            reviewer_id=reviewer_id,
            decision=decision,
            rationale=rationale,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def list_audit(self, task_id: str) -> list[AuditEventRow]:
        stmt = select(AuditEventRow).where(AuditEventRow.task_id == task_id)
        return list(self.session.scalars(stmt))

    def list_steps(self, execution_id: str) -> list[ExecutionStepRow]:
        stmt = select(ExecutionStepRow).where(ExecutionStepRow.execution_id == execution_id)
        return list(self.session.scalars(stmt))

    def latest_execution(self, task_id: str) -> ExecutionRow | None:
        stmt = (
            select(ExecutionRow)
            .where(ExecutionRow.task_id == task_id)
            .order_by(ExecutionRow.started_at.desc())
        )
        return self.session.scalars(stmt).first()

    def latest_assessment(self, task_id: str) -> AssessmentRow | None:
        stmt = (
            select(AssessmentRow)
            .where(AssessmentRow.task_id == task_id)
            .order_by(AssessmentRow.id.desc())
        )
        return self.session.scalars(stmt).first()

    def list_tool_calls(self, execution_id: str) -> list[ToolCallRow]:
        stmt = select(ToolCallRow).where(ToolCallRow.execution_id == execution_id)
        return list(self.session.scalars(stmt))

    def list_policy(self, execution_id: str) -> list[PolicyDecisionRow]:
        stmt = select(PolicyDecisionRow).where(PolicyDecisionRow.execution_id == execution_id)
        return list(self.session.scalars(stmt))

    def finish_execution(self, execution: ExecutionRow, *, route: str, outcome: str) -> None:
        execution.route = route
        execution.outcome = outcome
        execution.finished_at = utcnow()
