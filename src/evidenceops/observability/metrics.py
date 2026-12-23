"""In-process counters. Not a substitute for a metrics backend."""

from __future__ import annotations

from collections import Counter

COUNTERS: Counter[str] = Counter()


def inc(name: str, amount: int = 1) -> None:
    COUNTERS[name] += amount


def snapshot() -> dict[str, int]:
    return dict(COUNTERS)
