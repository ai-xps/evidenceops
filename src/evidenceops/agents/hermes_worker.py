"""Isolated Hermes worker process. Run with the Hermes Python, not EvidenceOps 3.12."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


def _disabled_native_toolsets() -> list[str]:
    """Disable every registered native toolset. MCP toolsets are named mcp-* and stay."""
    try:
        from toolsets import TOOLSETS

        return sorted(TOOLSETS)
    except Exception:
        return [
            "terminal",
            "file",
            "browser",
            "web",
            "skills",
            "memory",
            "todo",
            "delegation",
            "code_execution",
            "cronjob",
            "computer_use",
            "vision",
            "video",
            "video_gen",
            "image_gen",
            "tts",
            "clarify",
            "session_search",
            "moa",
            "search",
            "x_search",
        ]


def _write_result(request: dict[str, Any], payload: dict[str, Any]) -> None:
    path = request.get("result_path")
    encoded = json.dumps(payload)
    if path:
        Path(path).write_text(encoded, encoding="utf-8")
    else:
        sys.stdout.write(encoded)


def _load_model_config() -> dict[str, str]:
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    path = home / "config.yaml"
    model_name = os.environ.get("HERMES_MODEL", "")
    provider = os.environ.get("HERMES_PROVIDER", "")
    base_url = os.environ.get("HERMES_BASE_URL", "")
    if path.is_file():
        in_model = False
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("model:"):
                in_model = True
                continue
            if in_model and line and not line.startswith(" ") and not line.startswith("\t"):
                break
            stripped = line.strip()
            if in_model and stripped.startswith("default:") and not model_name:
                model_name = stripped.split(":", 1)[1].strip().strip('"')
            elif in_model and stripped.startswith("provider:") and not provider:
                provider = stripped.split(":", 1)[1].strip().strip('"')
            elif in_model and stripped.startswith("base_url:") and not base_url:
                base_url = stripped.split(":", 1)[1].strip().strip('"')
    return {"model": model_name, "provider": provider, "base_url": base_url}


def _tool_names() -> list[str]:
    from model_tools import get_tool_definitions

    tools = get_tool_definitions(
        enabled_toolsets=["mcp-evidenceops"],
        disabled_toolsets=_disabled_native_toolsets(),
        quiet_mode=True,
    )
    return sorted(
        {
            (item.get("function") or {}).get("name") or item.get("name")
            for item in tools
            if (item.get("function") or {}).get("name") or item.get("name")
        }
    )


def main() -> int:
    request = json.loads(sys.stdin.read() or "{}")
    hermes_root = Path(os.environ.get("HERMES_ROOT") or Path.home() / ".hermes" / "hermes-agent")
    sys.path.insert(0, str(hermes_root))
    try:
        from tools.mcp_tool import discover_mcp_tools

        discover_mcp_tools()
    except Exception:
        pass

    names = _tool_names()
    allowed_suffixes = ("search_evidence", "resolve_terminology")
    forbidden = [
        name
        for name in names
        if name not in {"search_evidence", "resolve_terminology"}
        and not str(name).endswith(allowed_suffixes)
    ]
    allowlisted = [
        name
        for name in names
        if str(name).endswith(allowed_suffixes) or name in {"search_evidence", "resolve_terminology"}
    ]
    isolated = not forbidden and bool(allowlisted)
    if request.get("probe_only"):
        _write_result(
            request,
            {
                "tools": names,
                "forbidden": forbidden,
                "allowlisted": allowlisted,
                "isolated": isolated,
                "reason": None if isolated else "allowlisted MCP tools were not visible or native tools remained",
            },
        )
        return 0 if isolated else 2

    if not isolated:
        _write_result(
            request,
            {
                "status": "blocked",
                "reason": "Hermes tool surface is not limited to the EvidenceOps allowlist",
                "tools": names,
                "forbidden": forbidden,
            },
        )
        return 2

    model_cfg = _load_model_config()
    try:
        from run_agent import AIAgent

        agent_kwargs: dict[str, Any] = {
            "quiet_mode": True,
            "skip_memory": True,
            "skip_context_files": True,
            "max_iterations": int(os.environ.get("HERMES_MAX_ITERATIONS") or 6),
            "enabled_toolsets": ["mcp-evidenceops"],
            "disabled_toolsets": _disabled_native_toolsets(),
            "save_trajectories": False,
            "load_soul_identity": False,
            "model": model_cfg.get("model") or "",
            "provider": model_cfg.get("provider") or None,
            "base_url": model_cfg.get("base_url") or None,
        }
        if (model_cfg.get("provider") or "") == "custom":
            # Local OpenAI-compatible servers such as Ollama ignore this placeholder.
            agent_kwargs["api_key"] = os.environ.get("HERMES_API_KEY") or "ollama"
        agent = AIAgent(**agent_kwargs)
        result = agent.run_conversation(request["prompt"])
    except Exception as exc:
        message = str(exc)
        lowered = message.lower()
        if any(token in lowered for token in ("api_key", "token", "secret", "password", "bearer ")):
            reason = f"Hermes invocation failed: {type(exc).__name__}"
        else:
            reason = f"Hermes invocation failed: {type(exc).__name__}: {message[:240]}"
        _write_result(
            request,
            {
                "status": "blocked",
                "reason": reason,
                "provider": model_cfg.get("provider") or "",
                "model": model_cfg.get("model") or "",
            },
        )
        return 2

    error_text = str(result.get("error") or result.get("final_response") or "")
    payload = {
        "status": "ok",
        "final_response": result.get("final_response") or "",
        "model": getattr(agent, "model", None) or result.get("model") or model_cfg.get("model"),
        "provider": result.get("provider") or model_cfg.get("provider") or "",
        "tools_visible": names,
        "api_calls": result.get("api_call_count") or result.get("iterations"),
        "usage": result.get("usage") or {},
    }
    if result.get("failed") or result.get("error") or not payload["final_response"] or not payload["model"]:
        payload["status"] = "blocked"
        if "does not support tools" in error_text:
            payload["reason"] = "configured model does not support Hermes tool calling"
        elif result.get("error"):
            payload["reason"] = "Hermes provider call failed"
        else:
            payload["reason"] = "Hermes returned no model identity or final response"
        _write_result(request, payload)
        return 2
    _write_result(request, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
