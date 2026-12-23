"""Opt-in genuine Hermes synthetic role run. Not a pass unless a real invocation occurs."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from evidenceops.agents.hermes import HermesAdapter, _hermes_commit
from evidenceops.domain.roles import RoleRequest


def main() -> int:
    # Local Ollama is the no-spend genuine path when Nous auth is unusable.
    os.environ.setdefault("EVIDENCEOPS_HERMES_LOCAL", "1")
    os.environ.setdefault("HERMES_MODEL", "gpt-oss:20b")
    os.environ.setdefault("HERMES_TIMEOUT_SECONDS", "180")
    adapter = HermesAdapter()
    capability = adapter.capability()
    result = adapter.run(
        RoleRequest(
            task_id="hermes-demo",
            execution_id="hermes-demo",
            role="claim_assessor",
            allowed_tools=[],
            evidence_refs=["synthetic"],
            query=(
                "Assess whether chest pain is a descendant of acute coronary syndrome "
                "using only supplied synthetic evidence. Return the required JSON object."
            ),
        )
    )
    report = {
        "scoreboard": "hermes_agent",
        "date": datetime.now(UTC).isoformat(),
        "hermes_commit": capability.get("commit") or _hermes_commit(adapter.hermes_root),
        "capability": capability,
        "status": result.status,
        "model_id": result.model_id,
        "provider": (result.payload or {}).get("provider"),
        "model": (result.payload or {}).get("model"),
        "tools_visible": (result.payload or {}).get("tools_visible"),
        "api_calls": (result.payload or {}).get("api_calls"),
        "limitations": result.limitations,
        "final_response_present": bool((result.payload or {}).get("final_response")),
        "local_ollama_override": os.environ.get("EVIDENCEOPS_HERMES_LOCAL") == "1",
        "notes": [
            "Global Hermes config remains Nous; dedicated worker used local custom Ollama because Nous auth is invalid_grant/relogin_required.",
            "gemma3:4b cannot be used for Hermes because the local Ollama registry reports that it does not support tools.",
            "qwen3:8b supports tools but its 40,960-token context is below the Hermes 64,000-token minimum.",
            "A blocked or installed-only Hermes result is not a pass.",
            "Cost is unknown/zero for local Ollama; no paid provider was called.",
        ],
    }
    if result.status != "ok" or not report["final_response_present"] or not result.model_id:
        report["score"] = "BLOCKED"
        report["scored_cases"] = 0
        report["worker"] = {
            "status": (result.payload or {}).get("worker", {}).get("status")
            if isinstance((result.payload or {}).get("worker"), dict)
            else None,
            "reason": result.limitations,
        }
    else:
        report["score"] = "GENUINE_INVOCATION"
        report["scored_cases"] = 1
        report["final_response_excerpt"] = str(result.payload.get("final_response"))[:500]
    out = Path("evals/reports/hermes_agent_demo.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["score"] == "GENUINE_INVOCATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
