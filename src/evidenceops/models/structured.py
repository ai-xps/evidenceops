"""Validate model JSON with at most one constrained repair attempt."""

from __future__ import annotations

import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from evidenceops.models.contracts import ModelMessage, ModelRequest, ModelResponse
from evidenceops.models.provider import ModelProvider, ModelProviderError

T = TypeVar("T", bound=BaseModel)


def _extract_json_object(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.lower().startswith("json"):
            stripped = stripped[4:]
        stripped = stripped.strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return stripped
    return stripped[start : end + 1]


def parse_model_json(text: str, schema: type[T]) -> T:
    try:
        payload = json.loads(_extract_json_object(text))
    except json.JSONDecodeError as exc:
        raise ModelProviderError("malformed", "model output was not JSON") from exc
    if not isinstance(payload, dict):
        raise ModelProviderError("malformed", "model output JSON must be an object")
    try:
        return schema.model_validate(payload)
    except ValidationError as exc:
        raise ModelProviderError("schema_invalid", "model output failed schema validation") from exc


def complete_structured(
    provider: ModelProvider,
    request: ModelRequest,
    schema: type[T],
) -> tuple[T, ModelResponse]:
    response = provider.complete(request)
    try:
        return parse_model_json(response.text, schema), response
    except ModelProviderError:
        repair = request.model_copy(
            update={
                "messages": [
                    *request.messages,
                    ModelMessage(
                        role="user",
                        content=(
                            "The previous output failed schema validation. Return one JSON object only, "
                            "with exactly the required keys and allowed enum values. No extra fields."
                        ),
                    ),
                ]
            }
        )
        repaired = provider.complete(repair)
        repaired = repaired.model_copy(update={"retries": response.retries + 1})
        return parse_model_json(repaired.text, schema), repaired
