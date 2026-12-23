"""Shared bounded role-worker contract. Native runtime semantics stay in each adapter."""

from __future__ import annotations

from typing import Protocol

from evidenceops.domain.roles import RoleRequest, RoleResult


class RoleWorker(Protocol):
    name: str
    mode: str

    def run(self, request: RoleRequest) -> RoleResult:
        """Produce a structured role result without taking over the workflow."""
