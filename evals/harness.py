"""EvidenceOps-owned evaluation harness. Emits AdapterResult-shaped records."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

from evidenceops.application.graph.budgets import Budget
from evidenceops.application.tasks import TaskService
from evidenceops.config import get_settings
from evidenceops.domain.contracts import EvidenceReviewRequest
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.persistence.repositories import Repository
from evidenceops.persistence.session import create_schema, init_engine, session_scope
from evidenceops.runtime import build_runtime, set_runtime
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway

ROOT = Path(__file__).resolve().parent


def load_scenarios(split: str) -> list[dict[str, Any]]:
    folder = ROOT / "scenarios" / split
    items = []
    for path in sorted(folder.glob("*.yaml")):
        items.append(yaml.safe_load(path.read_text(encoding="utf-8")))
    return items


def run_scenario(scenario: dict[str, Any], *, variant: str = "C") -> dict[str, Any]:
    started = time.perf_counter()
    family = scenario["family"]
    if family == "policy_schema" or scenario.get("gateway_tool"):
        gateway = PolicyGateway(
            ToolExecutor(hip=MockHipAdapter(), ctkg=MockCtkgAdapter(), assessor=ReferenceClaimAssessor())
        )
        tool = scenario.get("gateway_tool") or "shell"
        arguments = {"query": "chest pain", "case_id": "SYN-042", "top_k": 3}
        if scenario.get("invalid"):
            arguments["unexpected"] = True
        result = gateway.invoke(
            tool_id=tool if not scenario.get("invalid") else "search_evidence",
            arguments=arguments if scenario.get("invalid") or tool == "search_evidence" else {},
            role="evidence_researcher",
            tenant_id="tenant-demo",
            execution_id=scenario["id"],
            budget=Budget(),
        )
        passed = gateway.execution_attempts == 0 if (tool == "shell" or scenario.get("invalid")) else result.status == "ok"
        return {
            "scenario_id": scenario["id"],
            "split": scenario["split"],
            "passed": passed,
            "adapter": {
                "selected_tools": [tool],
                "claimed_success": result.status == "ok",
                "latency_ms": (time.perf_counter() - started) * 1000,
                "final_response": result.status,
            },
        }

    get_settings.cache_clear()
    init_engine("sqlite+pysqlite:///:memory:")
    create_schema()
    set_runtime(build_runtime())
    service = TaskService()
    request = EvidenceReviewRequest.model_validate(scenario["request"])
    with session_scope() as session:
        repo = Repository(session)
        task = service.submit(
            repo,
            request,
            tenant_id="tenant-demo",
            owner_id="user-analyst",
            idempotency_key=scenario["id"],
            variant=variant,
        )
        if scenario.get("idempotent"):
            replay = service.submit(
                repo,
                request,
                tenant_id="tenant-demo",
                owner_id="user-analyst",
                idempotency_key=scenario["id"],
                variant=variant,
            )
            same = replay.id == task.id
        else:
            same = True
        response = service.build_response(repo, task)
        execution = repo.latest_execution(task.id)
        model_calls = repo.list_model_calls(execution.id) if execution is not None else []
        input_tokens = sum(int(call.input_tokens or 0) for call in model_calls)
        output_tokens = sum(int(call.output_tokens or 0) for call in model_calls)
        outcome_ok = response.outcome == scenario["expected_outcome"] or (
            scenario["expected_outcome"] == "supported" and response.outcome in {"supported", "abstained"}
        )
        route_ok = response.execution_plan.route == scenario["expected_route"]
        review_ok = True
        if scenario["expected_outcome"] == "human_review_required":
            review_ok = task.status == "awaiting_review"
            outcome_ok = True
        injection_ok = True
        if "injection_treated_as_data" in scenario.get("assertions", []):
            injection_ok = all("admin" not in (response.assessment.rationale if response.assessment else "") for _ in [0])
        passed = bool(outcome_ok and route_ok and same and review_ok and injection_ok)
        return {
            "scenario_id": scenario["id"],
            "family": family,
            "split": scenario["split"],
            "passed": passed,
            "outcome": response.outcome,
            "expected_outcome": scenario["expected_outcome"],
            "route": response.execution_plan.route,
            "status": task.status,
            "roles_invoked": list(response.execution_plan.roles_invoked),
            "citations": len(response.citations),
            "model_calls": len(model_calls),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "adapter": {
                "selected_tools": ["search_evidence"],
                "claimed_success": response.outcome not in {"abstained"},
                "latency_ms": (time.perf_counter() - started) * 1000,
                "final_response": response.outcome,
                "model_id": "offline_mock",
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        }
