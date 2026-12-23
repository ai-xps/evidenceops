"""Compare variants A/B/C/D and labelled A0 ablation on the development split."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.generate_scenarios import generate
from evals.harness import load_scenarios, run_scenario

EVALS = Path(__file__).resolve().parent


def main() -> None:
    if not list((EVALS / "scenarios" / "dev").glob("*.yaml")):
        generate()
    scenarios = [item for item in load_scenarios("dev") if item["family"] != "policy_schema"]
    report: dict = {
        "scoreboard": "evidenceops_offline",
        "split": "dev",
        "mode": "mock",
        "date": datetime.now(UTC).date().isoformat(),
        "protocol": "primary A/B/C/D share verifier and review gates; A0 is excluded from ranking",
        "variants": {},
        "ablation": {},
        "limitations": [
            "Offline mock comparison is not a model-backed optimisation claim.",
            "Variant D offline equals C plus provenance-aware cache.",
            "A0 is a no-verifier ablation and is not a primary baseline.",
        ],
    }
    for variant in ["A", "B", "C", "D"]:
        results = [run_scenario(item, variant=variant) for item in scenarios]
        passed = sum(1 for item in results if item["passed"])
        report["variants"][variant] = {
            "numerator": passed,
            "denominator": len(results),
            "results": results,
        }
    for name, variant in [("parallel_disabled", "B"), ("A0_no_verifier_ablation", "A0")]:
        results = [run_scenario(item, variant=variant) for item in scenarios]
        passed = sum(1 for item in results if item["passed"])
        report["ablation"][name] = {"numerator": passed, "denominator": len(results)}
    out = EVALS / "reports" / "orchestration_compare.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = EVALS / "reports" / "orchestration_compare.md"
    lines = [
        "# Orchestration comparison",
        "",
        f"Date: {report['date']}. Split: development. Mode: mock. Scoreboard: evidenceops_offline.",
        "",
        "Primary A shares verifier and review gates. A0 is a labelled ablation and is excluded from ranking.",
        "These figures do not claim that a later variant is optimised without measured held-out evidence.",
        "",
        "| Variant | Passed | Denominator |",
        "| --- | --- | --- |",
    ]
    for variant, payload in report["variants"].items():
        lines.append(f"| {variant} | {payload['numerator']} | {payload['denominator']} |")
    lines += ["", "## Ablation", ""]
    for name, payload in report["ablation"].items():
        lines.append(f"- {name}: {payload['numerator']}/{payload['denominator']}")
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
