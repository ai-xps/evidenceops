"""Minimal MCP stdio server. Only search_evidence and resolve_terminology are exposed."""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from evidenceops.application.graph.budgets import Budget
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import MockCtkgAdapter
from evidenceops.integrations.hip import MockHipAdapter
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway

ALLOWED_TOOLS = {
    "search_evidence": {
        "description": "Read-only synthetic evidence retrieval through the EvidenceOps policy gateway.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["query", "case_id"],
            "properties": {
                "query": {"type": "string", "maxLength": 500},
                "case_id": {"type": "string", "default": "SYN-042"},
                "top_k": {"type": "integer", "minimum": 1, "maximum": 10},
            },
        },
        "role": "evidence_researcher",
    },
    "resolve_terminology": {
        "description": "Read-only synthetic terminology lookup through the EvidenceOps policy gateway.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["surface"],
            "properties": {
                "surface": {"type": "string", "maxLength": 500},
                "release_id": {"type": ["string", "null"]},
            },
        },
        "role": "terminology_analyst",
    },
}


_FRAMING = "ndjson"


def _read_message() -> dict[str, Any] | None:
    global _FRAMING
    first = sys.stdin.buffer.readline()
    if not first:
        return None
    if first.lower().startswith(b"content-length:"):
        _FRAMING = "content-length"
        headers = {"content-length": first.decode("utf-8").split(":", 1)[1].strip()}
        while True:
            line = sys.stdin.buffer.readline()
            if not line:
                return None
            if line in {b"\r\n", b"\n"}:
                break
            key, _, value = line.decode("utf-8").partition(":")
            headers[key.strip().lower()] = value.strip()
        length = int(headers.get("content-length") or "0")
        if length <= 0:
            return None
        body = sys.stdin.buffer.read(length)
        return json.loads(body.decode("utf-8"))
    _FRAMING = "ndjson"
    text = first.decode("utf-8").strip()
    if not text:
        return _read_message()
    return json.loads(text)


def _debug(message: str) -> None:
    path = os.environ.get("EVIDENCEOPS_MCP_DEBUG")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(message + "\n")


def _write_message(payload: dict[str, Any]) -> None:
    body = json.dumps(payload).encode("utf-8")
    if _FRAMING == "content-length":
        sys.stdout.buffer.write(f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body)
    else:
        sys.stdout.buffer.write(body + b"\n")
    sys.stdout.buffer.flush()


def _gateway() -> PolicyGateway:
    return PolicyGateway(
        ToolExecutor(
            hip=MockHipAdapter(),
            ctkg=MockCtkgAdapter(),
            assessor=ReferenceClaimAssessor(),
        )
    )


def _handle(message: dict[str, Any], gateway: PolicyGateway) -> dict[str, Any] | None:
    method = message.get("method")
    msg_id = message.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "evidenceops-gateway", "version": "0.1.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        tools = [
            {
                "name": name,
                "description": spec["description"],
                "inputSchema": spec["inputSchema"],
            }
            for name, spec in ALLOWED_TOOLS.items()
        ]
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": tools}}
    if method == "tools/call":
        params = message.get("params") or {}
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        spec = ALLOWED_TOOLS.get(name)
        if spec is None:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"status": "denied", "reason": "tool_not_allowlisted"})}],
                    "isError": True,
                },
            }
        result = gateway.invoke(
            tool_id=name,
            arguments=arguments,
            role=str(spec["role"]),
            tenant_id="tenant-demo",
            execution_id=os.environ.get("EVIDENCEOPS_MCP_EXECUTION_ID") or "hermes-mcp",
            budget=Budget(),
        )
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps({"status": result.status, "output": result.output, "error": result.error_category})}],
                "isError": result.status != "ok",
            },
        }
    if msg_id is None:
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "method not found"}}


def main() -> None:
    gateway = _gateway()
    while True:
        message = _read_message()
        if message is None:
            _debug("eof")
            break
        _debug(f"recv {message.get('method')} id={message.get('id')}")
        response = _handle(message, gateway)
        if response is not None:
            _write_message(response)


if __name__ == "__main__":
    main()
