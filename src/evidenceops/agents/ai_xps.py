"""AI-XPS role worker over EvidenceOps tools. This is not Hermes and not HIP MCP."""

from __future__ import annotations

from evidenceops.domain.roles import RoleRequest, RoleResult


class AIXPSAgentAdapter:
    name = "ai_xps"
    mode = "ai_xps"

    def run(self, request: RoleRequest) -> RoleResult:
        return RoleResult(
            role=request.role,
            status="ok",
            payload={
                "mode": self.mode,
                "tools": request.allowed_tools,
                "note": "AI-XPS adapter uses the EvidenceOps policy gateway",
            },
            limitations=["HIP remains a retrieval service, not a tool-calling agent"],
        )
