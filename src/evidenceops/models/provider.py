"""ModelProvider protocol and fail-closed errors."""

from __future__ import annotations

from typing import Protocol

from evidenceops.models.contracts import ModelRequest, ModelResponse


class ModelProviderError(RuntimeError):
    """Provider failure that must not be replaced by the deterministic assessor."""

    def __init__(self, category: str, message: str) -> None:
        super().__init__(message)
        self.category = category


class ModelProvider(Protocol):
    name: str
    model: str

    def complete(self, request: ModelRequest) -> ModelResponse:
        """Invoke the configured provider once. Callers validate structured output."""
