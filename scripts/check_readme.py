"""Fail CI unless README headings, links, and example JSON are valid."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from evidenceops.domain.contracts import EvidenceOpsResponse, EvidenceReviewRequest

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
REQUIRED = [
    "Purpose and status",
    "Capabilities and non-goals",
    "Quick start",
    "Architecture",
    "Orchestration",
    "Example request and response",
    "Integration matrix",
    "Configuration",
    "Development and tests",
    "Evaluation",
    "Security",
    "Operations",
    "AWS and Terraform",
    "Limitations and FAQ",
    "Further documentation",
]


def main() -> int:
    text = README.read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", text, flags=re.M)
    missing = [item for item in REQUIRED if item not in headings]
    if missing:
        print("missing headings:", missing)
        return 1
    for match in re.findall(r"\(([^)]+)\)", text):
        if match.startswith("http") or match.startswith("#"):
            continue
        target = (ROOT / match).resolve()
        if not target.exists():
            print("broken link:", match)
            return 1
    blocks = re.findall(r"```json\n(.*?)```", text, flags=re.S)
    if len(blocks) < 2:
        print("expected request and response JSON examples")
        return 1
    EvidenceReviewRequest.model_validate(json.loads(blocks[0]))
    EvidenceOpsResponse.model_validate(json.loads(blocks[1]))
    print("README checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
