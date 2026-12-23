"""Native model role worker. The graph remains the supervisor."""

from __future__ import annotations

import json

from evidenceops.domain.roles import RoleRequest, RoleResult
from evidenceops.models.contracts import ModelMessage, ModelRequest
from evidenceops.models.prompts import PROMPT_VERSION, build_messages
from evidenceops.models.provider import ModelProvider, ModelProviderError
from evidenceops.models.schemas import QueryProposal, SurfaceProposal
from evidenceops.models.structured import complete_structured


class NativeModelRoleWorker:
    name = "native_model"
    mode = "native_model"

    def __init__(self, provider: ModelProvider) -> None:
        self.provider = provider

    def run(self, request: RoleRequest) -> RoleResult:
        try:
            if request.role == "evidence_researcher":
                query_parsed, response = complete_structured(
                    self.provider,
                    _request("evidence_researcher", json.dumps({"question": request.query or ""})),
                    QueryProposal,
                )
                return RoleResult(
                    role=request.role,
                    status="ok",
                    payload={**query_parsed.model_dump(), "usage": response.model_dump()},
                    model_id=f"{response.provider}:{response.model}",
                    token_usage=_usage(response),
                )
            if request.role == "terminology_analyst":
                surface_parsed, response = complete_structured(
                    self.provider,
                    _request("terminology_analyst", json.dumps({"query": request.query or "chest pain"})),
                    SurfaceProposal,
                )
                return RoleResult(
                    role=request.role,
                    status="ok",
                    payload={**surface_parsed.model_dump(), "usage": response.model_dump()},
                    model_id=f"{response.provider}:{response.model}",
                    token_usage=_usage(response),
                )
        except ModelProviderError as exc:
            return RoleResult(
                role=request.role,
                status="failed",
                payload={"blocked": True, "category": exc.category},
                limitations=[str(exc)],
            )
        return RoleResult(
            role=request.role,
            status="failed",
            payload={"reason": "role is executed through the assessor or verifier path"},
            limitations=["coordinator remains deterministic"],
        )


def _request(role: str, payload: str) -> ModelRequest:
    return ModelRequest(
        role=role,
        prompt_version=PROMPT_VERSION,
        messages=[ModelMessage.model_validate(item) for item in build_messages(role, payload)],
    )


def _usage(response) -> dict[str, int] | None:
    if response.input_tokens is None and response.output_tokens is None:
        return None
    return {
        "input_tokens": int(response.input_tokens or 0),
        "output_tokens": int(response.output_tokens or 0),
    }
