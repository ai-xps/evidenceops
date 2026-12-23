"""Run the frozen held-out split once and report separately from development."""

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
    if not list((EVALS / "scenarios" / "heldout").glob("*.yaml")):
        generate()
    scenarios = load_scenarios("heldout")
    results = [run_scenario(item, variant="C") for item in scenarios]
    passed = sum(1 for item in results if item["passed"])
    report = {
        "scoreboard": "evidenceops_offline",
        "split": "heldout",
        "mode": "mock",
        "date": datetime.now(UTC).date().isoformat(),
        "numerator": passed,
        "denominator": len(results),
        "results": results,
        "limitations": [
            "Held-out results are independent of development tuning.",
            "This is not a clinical validation study.",
        ],
    }
    out = EVALS / "reports" / "heldout.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = EVALS / "reports" / "heldout.md"
    md.write_text(
        "\n".join(
            [
                "# Held-out evaluation",
                "",
                f"Date: {report['date']}. Mode: mock. Scoreboard: evidenceops_offline.",
                f"Result: {passed}/{len(results)} held-out scenarios passed.",
                "",
                "Development results are reported separately and were not used as this denominator.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
