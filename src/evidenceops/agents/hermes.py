"""Hermes adapter. A blocked run is reported as blocked, never as a Hermes pass."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from pathlib import Path
from typing import Any

from evidenceops.domain.roles import RoleRequest, RoleResult

WORKER_SCHEMA = "evidenceops.hermes.v1"


class HermesAdapter:
    name = "hermes"
    mode = "hermes"

    def __init__(self) -> None:
        self.hermes_root = Path(os.getenv("HERMES_ROOT", str(Path.home() / ".hermes" / "hermes-agent")))
        self.hermes_python = Path(
            os.getenv("HERMES_PYTHON", str(self.hermes_root / "venv" / "bin" / "python"))
        )

    def capability(self) -> dict[str, str | bool]:
        installed = (self.hermes_root / "run_agent.py").is_file() and self.hermes_python.is_file()
        if not installed:
            return {
                "installed": False,
                "blocked": True,
                "reason": "Hermes runtime or Hermes Python is not installed",
            }
        probe = self._invoke({"probe_only": True, "schema": WORKER_SCHEMA}, timeout=45)
        if probe.get("status") == "blocked" or probe.get("isolated") is not True:
            return {
                "installed": True,
                "blocked": True,
                "reason": str(probe.get("reason") or "Hermes tool isolation could not be guaranteed"),
                "tools": ",".join(probe.get("tools") or []),
            }
        return {
            "installed": True,
            "blocked": False,
            "reason": "isolated worker probe passed; a genuine model call is still required",
            "tools": ",".join(probe.get("tools") or []),
            "root": str(self.hermes_root),
            "commit": _hermes_commit(self.hermes_root),
        }

    def run(self, request: RoleRequest) -> RoleResult:
        capability = self.capability()
        if capability.get("blocked"):
            return RoleResult(
                role=request.role,
                status="failed",
                payload={"blocked": True, "capability": capability},
                limitations=[str(capability["reason"])],
            )
        prompt = _role_prompt(request)
        raw = self._invoke(
            {"schema": WORKER_SCHEMA, "role": request.role, "prompt": prompt, "execution_id": request.execution_id},
            timeout=int(os.getenv("HERMES_TIMEOUT_SECONDS") or 180),
        )
        if raw.get("status") != "ok" or not raw.get("final_response") or not raw.get("model"):
            return RoleResult(
                role=request.role,
                status="failed",
                payload={"blocked": True, "worker": _redact_worker(raw)},
                limitations=[str(raw.get("reason") or "Hermes worker failed")],
            )
        return RoleResult(
            role=request.role,
            status="ok",
            payload=raw,
            model_id=f"{raw.get('provider') or 'hermes'}:{raw.get('model')}",
            limitations=["Hermes output is untrusted and must be schema-validated"],
        )

    def _invoke(self, payload: dict[str, Any], *, timeout: int) -> dict[str, Any]:
        env = os.environ.copy()
        home = self._prepare_home()
        env["HERMES_HOME"] = str(home)
        env["HERMES_ROOT"] = str(self.hermes_root)
        env["HERMES_MAX_ITERATIONS"] = os.getenv("HERMES_MAX_ITERATIONS", "6")
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[2]) + os.pathsep + env.get("PYTHONPATH", "")
        worker = Path(__file__).with_name("hermes_worker.py")
        result_path = home / f"worker-result-{uuid.uuid4().hex}.json"
        payload = {**payload, "result_path": str(result_path)}
        try:
            completed = subprocess.run(
                [str(self.hermes_python), str(worker)],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                cwd=str(Path(__file__).resolve().parents[3]),
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"status": "blocked", "reason": "Hermes worker timed out"}
        parsed = _read_worker_payload(result_path, completed.stdout or "")
        if parsed is None:
            return {
                "status": "blocked",
                "reason": "Hermes worker returned non-JSON output"
                if completed.returncode in {0, 2}
                else "Hermes worker process failed",
                "stderr_tail": _safe_tail(completed.stderr or ""),
            }
        return parsed

    def _prepare_home(self) -> Path:
        home = Path(os.getenv("EVIDENCEOPS_HERMES_HOME") or Path.cwd() / ".hermes-evidenceops")
        home.mkdir(parents=True, exist_ok=True)
        config_path = home / "config.yaml"
        model_name, provider, base_url = _nonsecret_model_settings()
        project_root = Path(__file__).resolve().parents[3]
        # Keep the venv launcher path. Resolving the symlink would drop site-packages.
        mcp_python = os.getenv("EVIDENCEOPS_PYTHON") or str(project_root / ".venv" / "bin" / "python")
        config_path.write_text(
            "\n".join(
                [
                    "model:",
                    f"  default: {model_name}",
                    f"  provider: {provider}",
                    f"  base_url: {base_url}",
                    "mcp_servers:",
                    "  evidenceops:",
                    f"    command: {mcp_python}",
                    "    args: ['-m', 'evidenceops.mcp.server']",
                    "    env:",
                    f"      PYTHONPATH: {project_root / 'src'}",
                    f"      EVIDENCEOPS_MCP_DEBUG: {project_root / 'var' / 'mcp-debug.log'}",
                    "    tools:",
                    "      include: ['search_evidence', 'resolve_terminology']",
                    "      resources: false",
                    "      prompts: false",
                    "toolsets: ['mcp-evidenceops']",
                    "agent:",
                    "  disabled_toolsets: [terminal, file, browser, web, skills, memory, todo, delegation, code_execution, cronjob, computer_use, vision, video, video_gen, image_gen, tts, clarify, session_search, moa, search, x_search, homeassistant, kanban, discord, discord_admin, yuanbao, feishu_doc, feishu_drive, spotify, debugging, context_engine]",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        auth_link = home / "auth.json"
        source_auth = Path.home() / ".hermes" / "auth.json"
        if source_auth.is_file() and not auth_link.exists():
            auth_link.symlink_to(source_auth)
        return home


def _role_prompt(request: RoleRequest) -> str:
    from evidenceops.models.prompts import ROLE_INSTRUCTIONS, SYSTEM

    instruction = ROLE_INSTRUCTIONS.get(request.role, "Return JSON only.")
    tool_rule = "Do not call tools. Return JSON only."
    if request.role == "evidence_researcher":
        tool_rule = (
            "You must call mcp_evidenceops_search_evidence with query, case_id SYN-042 and top_k 3, "
            "then return the required JSON object."
        )
    elif request.role == "terminology_analyst":
        tool_rule = (
            "You must call mcp_evidenceops_resolve_terminology with the surface form, "
            "then return the required JSON object."
        )
    return (
        f"{SYSTEM} {instruction} {tool_rule} "
        "Do not request native tools, shell, files, browsers, or nested agents. "
        f"Role: {request.role}. Allowed tools: {request.allowed_tools}. "
        f"Query: {request.query or ''}. Evidence refs: {request.evidence_refs}."
    )


def _read_worker_payload(result_path: Path, stdout: str) -> dict[str, Any] | None:
    if result_path.is_file():
        try:
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            result_path.unlink(missing_ok=True)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            return None
    text = (stdout or "").strip()
    if not text:
        return None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        start = text.rfind("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            payload = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return payload if isinstance(payload, dict) else None


def _redact_worker(raw: dict[str, Any]) -> dict[str, Any]:
    allowed = {"status", "reason", "provider", "model", "tools", "forbidden", "isolated"}
    return {key: raw[key] for key in allowed if key in raw}


def _safe_tail(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("token", "api_key", "secret", "password", "bearer ")):
        return "stderr omitted because it may contain credential material"
    return text[-400:]


def _hermes_commit(root: Path) -> str:
    git_dir = root / ".git"
    head = git_dir / "HEAD"
    if not head.is_file():
        return "unknown"
    ref = head.read_text(encoding="utf-8").strip()
    if ref.startswith("ref:"):
        ref_path = git_dir / ref.split(" ", 1)[1]
        if ref_path.is_file():
            return ref_path.read_text(encoding="utf-8").strip()[:12]
    return ref[:12]


def _nonsecret_model_settings() -> tuple[str, str, str]:
    if os.getenv("EVIDENCEOPS_HERMES_LOCAL") == "1":
        return (
            os.getenv("HERMES_MODEL") or "gpt-oss:20b",
            os.getenv("HERMES_PROVIDER") or "custom",
            os.getenv("HERMES_BASE_URL") or "http://127.0.0.1:11434/v1",
        )
    cfg = Path.home() / ".hermes" / "config.yaml"
    model_name = os.getenv("HERMES_MODEL", "")
    provider = os.getenv("HERMES_PROVIDER", "")
    base_url = os.getenv("HERMES_BASE_URL", "")
    if cfg.is_file():
        text = cfg.read_text(encoding="utf-8", errors="replace")
        in_model = False
        for line in text.splitlines():
            if line.startswith("model:"):
                in_model = True
                continue
            if in_model and line and not line.startswith(" ") and not line.startswith("\t"):
                break
            stripped = line.strip()
            if in_model and stripped.startswith("default:") and not model_name:
                model_name = stripped.split(":", 1)[1].strip()
            elif in_model and stripped.startswith("provider:") and not provider:
                provider = stripped.split(":", 1)[1].strip()
            elif in_model and stripped.startswith("base_url:") and not base_url:
                base_url = stripped.split(":", 1)[1].strip()
    return model_name or "unset", provider or "unset", base_url or ""
