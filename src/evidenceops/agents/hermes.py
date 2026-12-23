"""Hermes adapter. A blocked run is reported as blocked, never as a Hermes pass."""

from __future__ import annotations

import os
from pathlib import Path

from evidenceops.domain.roles import RoleRequest, RoleResult


class HermesAdapter:
    name = "hermes"
    mode = "hermes"

    def capability(self) -> dict[str, str | bool]:
        hermes_root = Path(os.getenv("HERMES_ROOT", str(Path.home() / ".hermes" / "hermes-agent")))
        installed = (hermes_root / "run_agent.py").is_file()
        # Presence of auth.json is not enough; Nous Portal access must be proven by a genuine run.
        return {
            "installed": installed,
            "root": str(hermes_root),
            "blocked": True,
            "reason": "Nous Portal access is not confirmed; model-backed Hermes remains blocked",
        }

    def run(self, request: RoleRequest) -> RoleResult:
        capability = self.capability()
        return RoleResult(
            role=request.role,
            status="failed",
            payload={"blocked": True, "capability": capability},
            limitations=[str(capability["reason"])],
        )
