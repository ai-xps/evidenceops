"""Deterministic offline role doubles. Results are labelled offline_mock."""

from __future__ import annotations

from evidenceops.domain.roles import RoleRequest, RoleResult


class OfflineRoleWorker:
    name = "offline"
    mode = "offline_mock"

    def run(self, request: RoleRequest) -> RoleResult:
        return RoleResult(
            role=request.role,
            status="ok",
            payload={"mode": self.mode, "prompt_version": request.prompt_version},
            limitations=["offline deterministic double; not a model-backed run"],
        )
