"""A/B/C/D runners share one compiled graph; only the variant flag changes.

A0 is a labelled no-verifier ablation and is excluded from primary rankings.
"""

from __future__ import annotations

VARIANTS = ("A", "B", "C", "D")
ABLATIONS = ("A0",)
