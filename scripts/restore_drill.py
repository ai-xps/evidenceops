"""Local restore drill using SQLite dump semantics documented for Postgres pg_dump."""

from __future__ import annotations

from pathlib import Path

from evidenceops.demo import run_demo


def main() -> None:
    payload = run_demo()
    out = Path("var/restore-drill.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(str(payload.get("outcome")), encoding="utf-8")
    print("restore drill recorded", payload.get("outcome"))


if __name__ == "__main__":
    main()
