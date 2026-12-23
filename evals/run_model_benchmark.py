"""Paired native-model A/B/C/D comparison on the frozen development subset."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.harness import load_scenarios, run_scenario

FROZEN_IDS = ["DEV-015", "DEV-021", "DEV-027", "DEV-033"]
EVALS = Path(__file__).resolve().parent


def _git_state() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        completed = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
        return (completed.stdout or "").strip()

    dirty = _run(["git", "status", "--porcelain"])
    return {
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "dirty": "dirty" if dirty else "clean",
    }


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    provider = os.environ.get("EVIDENCEOPS_MODEL_PROVIDER", "")
    model = os.environ.get("EVIDENCEOPS_MODEL_NAME", "")
    report: dict = {
        "scoreboard": "evidenceops_model",
        "protocol": "evals/PROTOCOL_MODEL.md",
        "date": datetime.now(UTC).isoformat(),
        "git": _git_state(),
        "split": "dev-frozen-paired-subset",
        "scenario_ids": FROZEN_IDS,
        "provider": provider,
        "model": model,
        "repeats": 1,
        "cost": "unknown_local_ollama" if provider == "ollama" else "unknown",
        "variants": {},
        "limitations": [
            "Held-out data was not used.",
            "One repeat cannot estimate variance.",
            "This is not a clinical result.",
            "Historical mock reports remain on evidenceops_offline.",
        ],
    }
    if dry_run:
        report["dry_run"] = True
        report["estimated_tasks"] = len(FROZEN_IDS) * 4
        print(json.dumps(report, indent=2))
        return 0
    if not provider or not model:
        print("Set EVIDENCEOPS_MODEL_PROVIDER and EVIDENCEOPS_MODEL_NAME.")
        return 2
    os.environ["EVIDENCEOPS_WORKER_MODE"] = "native_model"
    os.environ.setdefault("EVIDENCEOPS_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    os.environ.setdefault("EVIDENCEOPS_INTEGRATION_MODE", "mock")
    os.environ.setdefault("EVIDENCEOPS_CHECKPOINTER", "memory")
    os.environ.setdefault("EVIDENCEOPS_MODEL_TIMEOUT_SECONDS", "60")
    os.environ.setdefault("EVIDENCEOPS_WALL_CLOCK_SECONDS", "120")
    scenarios = [item for item in load_scenarios("dev") if item["id"] in FROZEN_IDS]
    scenarios.sort(key=lambda item: FROZEN_IDS.index(item["id"]))
    for variant in ["A", "B", "C", "D"]:
        results = []
        for item in scenarios:
            row = run_scenario(item, variant=variant)
            row["adapter"]["model_id"] = f"{provider}:{model}"
            results.append(row)
        passed = sum(1 for item in results if item["passed"])
        report["variants"][variant] = {
            "numerator": passed,
            "denominator": len(results),
            "latency_ms": [item["adapter"]["latency_ms"] for item in results],
            "results": results,
        }
    out = EVALS / "reports" / "model_orchestration_compare.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Native-model orchestration comparison",
        "",
        f"Date: {report['date']}. Scoreboard: evidenceops_model. Model: {provider}:{model}.",
        "",
        "Frozen paired subset. Held-out data unused. Not a mock result.",
        "",
        "| Variant | Passed | Denominator |",
        "| --- | --- | --- |",
    ]
    for variant, payload in report["variants"].items():
        lines.append(f"| {variant} | {payload['numerator']} | {payload['denominator']} |")
    md = EVALS / "reports" / "model_orchestration_compare.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(md.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
