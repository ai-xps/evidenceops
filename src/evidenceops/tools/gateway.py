"""Deterministic policy gateway. Models may propose; this module decides."""

from __future__ import annotations

import time
from typing import Any

from pydantic import ValidationError

from evidenceops.application.graph.budgets import Budget
from evidenceops.application.graph.cache import ProvenanceCache
from evidenceops.domain.contracts import ToolExecutionResult
from evidenceops.domain.policy import PolicyDecision
from evidenceops.domain.roles import ROLE_TOOLS
from evidenceops.integrations.base import AdapterError
from evidenceops.observability.metrics import inc
from evidenceops.persistence.repositories import Repository
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.registry import FORBIDDEN_TOOLS, get_tool
from evidenceops.tools.schemas import TOOL_INPUT_MODELS

# Contract failures are not transient. Retrying them would hide a fail-closed boundary.
NON_RETRYABLE_ADAPTER_CATEGORIES = frozenset({"malformed", "schema_invalid"})


class PolicyGateway:
    """Validate, authorise, budget, execute, and audit every tool attempt."""

    def __init__(
        self,
        executor: ToolExecutor,
        *,
        repository: Repository | None = None,
        cache: ProvenanceCache | None = None,
        cache_enabled: bool = False,
    ) -> None:
        self.executor = executor
        self.repository = repository
        self.cache = cache
        self.cache_enabled = cache_enabled
        self.decisions: list[PolicyDecision] = []
        self.execution_attempts = 0

    def invoke(
        self,
        *,
        tool_id: str,
        arguments: dict[str, Any],
        role: str,
        tenant_id: str,
        execution_id: str,
        budget: Budget,
        context: dict[str, Any] | None = None,
    ) -> ToolExecutionResult:
        started = time.perf_counter()
        context = context or {}
        correlation_id = execution_id

        def deny(reason: str, status: str = "denied") -> ToolExecutionResult:
            inc("policy_denials")
            inc(f"policy_denials_{reason}")
            decision = PolicyDecision(
                decision="deny",
                reason=reason,
                tool_id=tool_id,
                role=role,
                correlation_id=correlation_id,
            )
            self.decisions.append(decision)
            if self.repository is not None:
                self.repository.save_policy(execution_id, decision.model_dump())
                self.repository.save_tool_call(
                    execution_id=execution_id,
                    tool=tool_id,
                    intent={"arguments": arguments, "role": role},
                    result={"status": status, "reason": reason},
                    status=status,
                )
            return ToolExecutionResult(
                status=status,  # type: ignore[arg-type]
                error_category=reason,
                duration_ms=(time.perf_counter() - started) * 1000,
                execution_id=execution_id,
            )

        if tool_id in FORBIDDEN_TOOLS or get_tool(tool_id) is None:
            return deny("unknown_or_forbidden_tool")
        spec = get_tool(tool_id)
        assert spec is not None
        model = TOOL_INPUT_MODELS[tool_id]
        try:
            parsed = model.model_validate(arguments)  # type: ignore[attr-defined]
        except ValidationError:
            return deny("invalid_arguments", "invalid")
        allowed = ROLE_TOOLS.get(role, frozenset())
        if role not in spec.allowed_roles or tool_id not in allowed:
            return deny("role_not_permitted")
        if not budget.can_spend(role):
            return deny("budget_exhausted")

        cache_key = None
        if (
            self.cache_enabled
            and self.cache is not None
            and tool_id in {"search_evidence", "resolve_terminology"}
        ):
            version = str(arguments.get("release_id") or arguments.get("case_id") or "v1")
            query = str(arguments.get("query") or arguments.get("surface") or "")
            cache_key = self.cache.make_key(
                tenant_id=tenant_id,
                tool=tool_id,
                version=version,
                query=query,
                config_hash="v1",
            )
            cached = self.cache.get(cache_key)
            if cached is not None:
                decision = PolicyDecision(
                    decision="allow",
                    reason="cache_hit",
                    tool_id=tool_id,
                    role=role,
                    correlation_id=correlation_id,
                )
                self.decisions.append(decision)
                return ToolExecutionResult(
                    status="ok",
                    output=cached,
                    duration_ms=(time.perf_counter() - started) * 1000,
                    execution_id=execution_id,
                    metadata={"cache": "hit"},
                )

        decision = PolicyDecision(
            decision="allow",
            reason="validated",
            tool_id=tool_id,
            role=role,
            correlation_id=correlation_id,
        )
        self.decisions.append(decision)
        if self.repository is not None:
            self.repository.save_policy(execution_id, decision.model_dump())
            self.repository.save_tool_call(
                execution_id=execution_id,
                tool=tool_id,
                intent={"arguments": parsed.model_dump(), "role": role},
                result=None,
                status="intent",
            )

        retries = 0
        last_error = None
        while True:
            try:
                budget.spend(role)
                self.execution_attempts += 1
                output = self.executor.execute(tool_id, parsed.model_dump(), context)
                if cache_key and self.cache is not None:
                    self.cache.put(cache_key, output)
                if self.repository is not None:
                    self.repository.save_tool_call(
                        execution_id=execution_id,
                        tool=tool_id,
                        intent={"arguments": parsed.model_dump(), "role": role},
                        result={"output": output},
                        status="ok",
                    )
                return ToolExecutionResult(
                    status="ok",
                    output=output,
                    retry_count=retries,
                    duration_ms=(time.perf_counter() - started) * 1000,
                    execution_id=execution_id,
                    metadata={"cache": "miss" if cache_key else "disabled"},
                )
            except AdapterError as exc:
                last_error = f"{exc.category}: {exc}"
                if exc.category in NON_RETRYABLE_ADAPTER_CATEGORIES or retries >= spec.max_retries:
                    break
                retries += 1
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                if retries >= spec.max_retries:
                    break
                retries += 1
        inc("tool_failures")
        if self.repository is not None:
            self.repository.save_tool_call(
                execution_id=execution_id,
                tool=tool_id,
                intent={"arguments": parsed.model_dump(), "role": role},
                result={"error": last_error},
                status="failed",
            )
        return ToolExecutionResult(
            status="failed",
            error_category=last_error,
            retry_count=retries,
            duration_ms=(time.perf_counter() - started) * 1000,
            execution_id=execution_id,
        )
