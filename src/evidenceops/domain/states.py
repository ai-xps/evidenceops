"""Legal task-state transitions. Illegal edges fail closed and are audited."""

from __future__ import annotations

from typing import Literal

TaskStatus = Literal[
    "submitted",
    "queued",
    "running",
    "awaiting_review",
    "awaiting_information",
    "completed",
    "abstained",
    "failed",
    "cancelled",
]

TRANSITIONS: dict[str, frozenset[str]] = {
    "submitted": frozenset({"queued", "cancelled"}),
    "queued": frozenset({"running", "cancelled"}),
    "running": frozenset(
        {
            "completed",
            "abstained",
            "awaiting_review",
            "awaiting_information",
            "failed",
            "cancelled",
        }
    ),
    "awaiting_review": frozenset(
        {"completed", "abstained", "awaiting_information", "cancelled"}
    ),
    "awaiting_information": frozenset({"completed", "abstained", "cancelled"}),
    "completed": frozenset(),
    "abstained": frozenset(),
    "failed": frozenset(),
    "cancelled": frozenset(),
}


class IllegalTransitionError(ValueError):
    """Raised when a caller asks for a transition the state machine does not allow."""


def assert_transition(current: str, nxt: str) -> None:
    """Reject any edge that is not listed in TRANSITIONS."""

    allowed = TRANSITIONS.get(current, frozenset())
    if nxt not in allowed:
        raise IllegalTransitionError(f"illegal transition {current} -> {nxt}")
