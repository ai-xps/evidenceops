"""Shared adapter health and error types."""

from __future__ import annotations

from dataclasses import dataclass


class AdapterError(RuntimeError):
    """Typed adapter failure visible to orchestration."""

    def __init__(self, category: str, message: str) -> None:
        super().__init__(message)
        self.category = category


@dataclass(frozen=True)
class AdapterHealth:
    name: str
    available: bool
    mode: str
    detail: str = ""
