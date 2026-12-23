"""Cost fields distinguish measured usage from estimates. Offline runs have no provider cost."""

from __future__ import annotations

from typing import Any


def cost_record(*, measured: bool, tokens: int | None, estimate: float | None) -> dict[str, Any]:
    return {
        "measured": measured,
        "tokens": tokens,
        "estimated_cost": estimate,
        "note": "offline mock runs have no provider invoice; estimates are labelled",
    }
