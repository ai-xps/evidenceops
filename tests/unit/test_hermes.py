from __future__ import annotations

import json
import subprocess
from unittest.mock import Mock

from evidenceops.agents.hermes import HermesAdapter
from evidenceops.application.graph.budgets import Budget
from evidenceops.domain.roles import RoleRequest
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.mcp.server import _FRAMING, ALLOWED_TOOLS, _handle, _read_message, _write_message
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


def test_hermes_capability_is_not_a_score() -> None:
    adapter = HermesAdapter()
    capability = adapter.capability()
    assert "blocked" in capability
    if capability.get("blocked"):
        result = adapter.run(
            RoleRequest(
                task_id="t",
                execution_id="e",
                role="evidence_researcher",
                allowed_tools=["search_evidence"],
            )
        )
        assert result.status == "failed"
        assert result.payload["blocked"] is True


def test_mcp_allowlist_excludes_review_and_shell() -> None:
    assert set(ALLOWED_TOOLS) == {"search_evidence", "resolve_terminology"}
    gateway = PolicyGateway(
        ToolExecutor(hip=MockHipAdapter(), ctkg=MockCtkgAdapter(), assessor=ReferenceClaimAssessor())
    )
    denied = _handle(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "terminal", "arguments": {}}},
        gateway,
    )
    assert denied is not None
    assert denied["result"]["isError"] is True
    listed = _handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, gateway)
    names = {item["name"] for item in listed["result"]["tools"]}
    assert names == {"search_evidence", "resolve_terminology"}
    ok = _handle(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "search_evidence", "arguments": {"query": "chest pain", "case_id": "SYN-042", "top_k": 3}},
        },
        gateway,
    )
    assert ok is not None
    assert ok["result"]["isError"] is False
    _ = Budget
    _ = _FRAMING
    _ = _read_message
    _ = _write_message


def test_hermes_timeout_is_blocked(monkeypatch) -> None:
    adapter = HermesAdapter()
    monkeypatch.setattr(adapter, "capability", lambda: {"blocked": False, "installed": True})

    def _timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(cmd="hermes", timeout=1)

    monkeypatch.setattr(subprocess, "run", _timeout)
    raw = adapter._invoke({"schema": "evidenceops.hermes.v1", "prompt": "x"}, timeout=1)
    assert raw["status"] == "blocked"
    assert "timed out" in raw["reason"]


def test_hermes_malformed_output_is_blocked(monkeypatch, tmp_path) -> None:
    adapter = HermesAdapter()
    monkeypatch.setattr(adapter, "_prepare_home", lambda: tmp_path)

    def _bad(*_args, **_kwargs):
        return Mock(returncode=0, stdout="not-json", stderr="")

    monkeypatch.setattr(subprocess, "run", _bad)
    raw = adapter._invoke({"schema": "evidenceops.hermes.v1"}, timeout=1)
    assert raw["status"] == "blocked"


def test_hermes_success_requires_model_and_response(monkeypatch) -> None:
    adapter = HermesAdapter()
    monkeypatch.setattr(adapter, "capability", lambda: {"blocked": False, "installed": True})
    monkeypatch.setattr(
        adapter,
        "_invoke",
        lambda *_args, **_kwargs: {"status": "ok", "final_response": "", "model": ""},
    )
    result = adapter.run(
        RoleRequest(task_id="t", execution_id="e", role="claim_assessor", allowed_tools=[])
    )
    assert result.status == "failed"
    assert result.payload["blocked"] is True


def test_hermes_provider_error_is_not_a_pass(monkeypatch) -> None:
    adapter = HermesAdapter()
    monkeypatch.setattr(adapter, "capability", lambda: {"blocked": False, "installed": True})
    monkeypatch.setattr(
        adapter,
        "_invoke",
        lambda *_args, **_kwargs: {"status": "blocked", "reason": "Hermes invocation failed: RuntimeError"},
    )
    result = adapter.run(
        RoleRequest(task_id="t", execution_id="e", role="claim_assessor", allowed_tools=[])
    )
    assert result.status == "failed"
    assert "RuntimeError" in result.limitations[0]


def test_mcp_ndjson_round_trip(tmp_path, monkeypatch) -> None:
    import io
    import sys

    from evidenceops.mcp import server as mcp_server

    request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
    monkeypatch.setattr(sys, "stdin", Mock(buffer=io.BytesIO(request.encode("utf-8"))))
    monkeypatch.setattr(sys, "stdout", Mock(buffer=io.BytesIO()))
    message = mcp_server._read_message()
    assert message is not None
    assert message["method"] == "tools/list"
    assert mcp_server._FRAMING == "ndjson"
