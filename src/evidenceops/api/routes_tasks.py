"""Task submission and inspection routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from evidenceops.api.auth import Principal
from evidenceops.api.deps import get_principal, get_repo, get_task_service, idempotency_header
from evidenceops.application.tasks import ConflictError, TaskService
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.persistence.repositories import Repository

router = APIRouter(prefix="/api/v1")
TASK_NOT_FOUND = {"detail": "task not found"}


class OwnerInformationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    information: str = Field(min_length=1, max_length=4000)


def _visible_task(repo: Repository, task_id: str, principal: Principal):
    owner = None if principal.is_reviewer else principal.sub
    task = repo.get_task(task_id, principal.tenant_id, owner_id=owner)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")
    return task


@router.post("/tasks")
def create_task(
    request: EvidenceReviewRequest,
    principal: Principal = Depends(get_principal),
    repo: Repository = Depends(get_repo),
    tasks: TaskService = Depends(get_task_service),
    idempotency_key: str = Depends(idempotency_header),
) -> dict:
    if request.idempotency_key and request.idempotency_key != idempotency_key:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="idempotency key mismatch")
    try:
        task = tasks.submit(
            repo,
            request,
            tenant_id=principal.tenant_id,
            owner_id=principal.sub,
            idempotency_key=idempotency_key,
        )
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    response = tasks.build_response(repo, task)
    return {"task_id": task.id, "status": task.status, "result": response.model_dump()}


@router.get("/tasks/{task_id}")
def get_task(
    task_id: str,
    principal: Principal = Depends(get_principal),
    repo: Repository = Depends(get_repo),
    tasks: TaskService = Depends(get_task_service),
) -> dict:
    task = _visible_task(repo, task_id, principal)
    payload = {"task_id": task.id, "status": task.status, "case_id": task.case_id}
    if task.response_json:
        payload["result"] = task.response_json
    return payload


@router.get("/tasks/{task_id}/trace")
def get_trace(
    task_id: str,
    principal: Principal = Depends(get_principal),
    repo: Repository = Depends(get_repo),
) -> dict:
    task = _visible_task(repo, task_id, principal)
    execution = repo.latest_execution(task.id)
    if execution is None:
        return {"task_id": task.id, "steps": [], "tool_calls": [], "audit": []}
    return {
        "task_id": task.id,
        "execution_id": execution.id,
        "route": execution.route,
        "outcome": execution.outcome,
        "steps": [
            {"node": step.node, "role": step.role, "status": step.status, "detail": step.detail_json}
            for step in repo.list_steps(execution.id)
        ],
        "tool_calls": [
            {"tool": call.tool, "status": call.status, "intent": call.intent_json, "result": call.result_json}
            for call in repo.list_tool_calls(execution.id)
        ],
        "policy": [row.payload_json for row in repo.list_policy(execution.id)],
        "audit": [
            {"event_type": event.event_type, "payload": event.payload_json}
            for event in repo.list_audit(task.id)
        ],
        "model_calls": [
            {
                "role": call.role,
                "worker_mode": call.worker_mode,
                "provider": call.provider,
                "model": call.model,
                "prompt_version": call.prompt_version,
                "latency_ms": call.latency_ms,
                "input_tokens": call.input_tokens,
                "output_tokens": call.output_tokens,
                "status": call.status,
            }
            for call in repo.list_model_calls(execution.id)
        ],
        "budget": execution.budget_json,
        "graph_thread_id": execution.graph_thread_id,
    }


@router.post("/tasks/{task_id}/information")
def submit_information(
    task_id: str,
    body: OwnerInformationBody,
    principal: Principal = Depends(get_principal),
    repo: Repository = Depends(get_repo),
    tasks: TaskService = Depends(get_task_service),
) -> dict:
    if principal.is_reviewer:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="owner role required")
    task = _visible_task(repo, task_id, principal)
    try:
        tasks.submit_owner_information(repo, task, body.information)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found") from None
    return {"task_id": task.id, "status": task.status, "result": task.response_json}


@router.get("/tasks/{task_id}/report")
def get_report(
    task_id: str,
    principal: Principal = Depends(get_principal),
    repo: Repository = Depends(get_repo),
    tasks: TaskService = Depends(get_task_service),
) -> dict:
    task = _visible_task(repo, task_id, principal)
    result = task.response_json or tasks.build_response(repo, task).model_dump()
    return {
        "task_id": task.id,
        "status": task.status,
        "execution_plan": result.get("execution_plan"),
        "outcome": result.get("outcome"),
        "citations": result.get("citations"),
        "assessment": result.get("assessment"),
        "limitations": result.get("limitations"),
        "safety": result.get("safety"),
    }
