"""Typed model request and response metadata. Hidden chain-of-thought is never stored."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ModelMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant"]
    content: str


class ModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    prompt_version: str
    messages: list[ModelMessage]
    timeout_seconds: float = 30
    max_output_tokens: int = 800


class ModelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    request_id: str = ""
    finish_reason: str = ""
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: float = 0.0
    retries: int = 0
    raw_usage: dict[str, Any] = Field(default_factory=dict)
