"""Paired native-model A/B/C/D comparison on the frozen development graph cohort."""

from __future__ import annotations

import hashlib
import json
import os
import statistics
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.harness import load_scenarios, run_scenario

FROZEN_IDS = [f"DEV-{index:03d}" for index in range(9, 41)]
EVALS = Path(__file__).resolve().parent
HISTORICAL_REPORT = EVALS / "reports" / "model_orchestration_compare.json"


def _git_state() -> dict[str, str]:
    def _run(args: list[str]) -> str:
        completed = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
        return (completed.stdout or "").strip()

    dirty = _run(["git", "status", "--porcelain"])
    return {
        "commit": _run(["git", "rev-parse", "HEAD"]),
        "dirty": "dirty" if dirty else "clean",
    }


def _cohort_hash() -> str:
    digest = hashlib.sha256()
    for scenario_id in FROZEN_IDS:
        path = EVALS / "scenarios" / "dev" / f"{scenario_id}.yaml"
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    repeats = int(os.environ.get("EVIDENCEOPS_MODEL_REPEATS", "3"))
    provider = os.environ.get("EVIDENCEOPS_MODEL_PROVIDER", "")
    model = os.environ.get("EVIDENCEOPS_MODEL_NAME", "")
    report: dict = {
        "scoreboard": "evidenceops_model",
        "protocol": "evals/PROTOCOL_MODEL.md",
        "date": datetime.now(UTC).isoformat(),
        "git": _git_state(),
        "split": "dev-graph-cohort",
        "scenario_ids": FROZEN_IDS,
        "cohort_sha256": _cohort_hash(),
        "provider": provider,
        "model": model,
        "repeats": repeats,
        "cost": "unknown_local_ollama" if provider == "ollama" else "unknown",
        "token_totals": {},
        "variants": {},
        "paired_vs_a": {},
        "limitations": [
            "Held-out data was not used.",
            "This is not a clinical result.",
            "A0 is excluded from this primary ranking.",
            "Hermes is a separate scoreboard.",
            "Historical four-case unfair results remain in model_orchestration_compare.json.",
        ],
    }
    if dry_run:
        report["dry_run"] = True
        report["estimated_tasks"] = len(FROZEN_IDS) * 4 * repeats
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
    os.environ.setdefault("EVIDENCEOPS_WALL_CLOCK_SECONDS", "180")
    scenarios = [item for item in load_scenarios("dev") if item["id"] in FROZEN_IDS]
    scenarios.sort(key=lambda item: FROZEN_IDS.index(item["id"]))
    for variant in ["A", "B", "C", "D"]:
        repeat_rows = []
        latencies: list[float] = []
        input_tokens = 0
        output_tokens = 0
        model_calls = 0
        passed_total = 0
        denom_total = 0
        for repeat in range(1, repeats + 1):
            results = []
            for item in scenarios:
                row = run_scenario(item, variant=variant)
                row["repeat"] = repeat
                row["adapter"]["model_id"] = f"{provider}:{model}"
                results.append(row)
                latencies.append(float(row["adapter"]["latency_ms"]))
                input_tokens += int(row.get("input_tokens") or 0)
                output_tokens += int(row.get("output_tokens") or 0)
                model_calls += int(row.get("model_calls") or 0)
            passed = sum(1 for item in results if item["passed"])
            passed_total += passed
            denom_total += len(results)
            repeat_rows.append({"repeat": repeat, "numerator": passed, "denominator": len(results), "results": results})
        report["variants"][variant] = {
            "numerator": passed_total,
            "denominator": denom_total,
            "repeats": repeat_rows,
            "latency_ms": latencies,
            "latency_p50_ms": _percentile(latencies, 0.50),
            "latency_p95_ms": _percentile(latencies, 0.95),
            "latency_mean_ms": statistics.mean(latencies) if latencies else None,
            "model_calls": model_calls,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }
        report["token_totals"][variant] = {
            "model_calls": model_calls,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": "unknown_local",
        }
    baseline = report["variants"]["A"]["repeats"]
    for variant in ["B", "C", "D"]:
        diffs = []
        for repeat_index, repeat in enumerate(report["variants"][variant]["repeats"]):
            for case_index, row in enumerate(repeat["results"]):
                base = baseline[repeat_index]["results"][case_index]
                diffs.append(
                    {
                        "scenario_id": row["scenario_id"],
                        "repeat": row["repeat"],
                        "a_passed": base["passed"],
                        "variant_passed": row["passed"],
                        "delta": int(row["passed"]) - int(base["passed"]),
                    }
                )
        report["paired_vs_a"][variant] = {
            "variant_better": sum(1 for item in diffs if item["delta"] > 0),
            "a_better": sum(1 for item in diffs if item["delta"] < 0),
            "tied": sum(1 for item in diffs if item["delta"] == 0),
            "cases": diffs,
        }
    out = EVALS / "reports" / "model_orchestration_compare_fair.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Fair native-model orchestration comparison",
        "",
        f"Date: {report['date']}. Scoreboard: evidenceops_model. Model: {provider}:{model}.",
        f"Cohort SHA-256: `{report['cohort_sha256']}`. Repeats: {repeats}. Held-out unused.",
        "",
        "Primary A shares verifier and review gates. A0 is excluded. Not a mock result.",
        "",
        "| Variant | Passed | Denominator | P50 ms | P95 ms | Input tokens | Output tokens |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for variant, payload in report["variants"].items():
        lines.append(
            f"| {variant} | {payload['numerator']} | {payload['denominator']} | "
            f"{payload['latency_p50_ms']:.1f} | {payload['latency_p95_ms']:.1f} | "
            f"{payload.get('input_tokens', 0)} | {payload.get('output_tokens', 0)} |"
        )
    lines += ["", "## Paired differences versus A", ""]
    for variant, payload in report["paired_vs_a"].items():
        lines.append(
            f"- {variant}: better {payload['variant_better']}, A better {payload['a_better']}, tied {payload['tied']}"
        )
    if HISTORICAL_REPORT.exists():
        lines += ["", "Historical unfair four-case report remains in `evals/reports/model_orchestration_compare.md`."]
    md = EVALS / "reports" / "model_orchestration_compare_fair.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(md.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
