"""Local restore drill: mock demo plus optional Postgres dump into a clean database."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from evidenceops.demo import run_demo


def _postgres_drill() -> dict:
    container = os.getenv("EVIDENCEOPS_POSTGRES_CONTAINER", "09-evidenceops-postgres-1")
    dump_path = Path("var/evidenceops-restore.sql")
    dump_path.parent.mkdir(parents=True, exist_ok=True)
    dump = subprocess.run(
        ["docker", "exec", container, "pg_dump", "-U", "evidenceops", "evidenceops"],
        capture_output=True,
        text=True,
        check=False,
    )
    if dump.returncode != 0:
        return {"status": "skipped", "reason": "pg_dump unavailable", "stderr_tail": (dump.stderr or "")[-200:]}
    dump_path.write_text(dump.stdout, encoding="utf-8")
    subprocess.run(
        ["docker", "exec", container, "psql", "-U", "evidenceops", "-d", "postgres", "-c", "DROP DATABASE IF EXISTS evidenceops_restore;"],
        capture_output=True,
        text=True,
        check=False,
    )
    created = subprocess.run(
        ["docker", "exec", container, "psql", "-U", "evidenceops", "-d", "postgres", "-c", "CREATE DATABASE evidenceops_restore;"],
        capture_output=True,
        text=True,
        check=False,
    )
    if created.returncode != 0:
        return {"status": "failed", "reason": "could not create restore database"}
    restore = subprocess.run(
        ["docker", "exec", "-i", container, "psql", "-U", "evidenceops", "-d", "evidenceops_restore"],
        input=dump.stdout,
        capture_output=True,
        text=True,
        check=False,
    )
    tables = subprocess.run(
        [
            "docker",
            "exec",
            container,
            "psql",
            "-U",
            "evidenceops",
            "-d",
            "evidenceops_restore",
            "-c",
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "status": "ok" if restore.returncode == 0 else "failed",
        "dump_bytes": dump_path.stat().st_size,
        "table_count_query": (tables.stdout or "").strip(),
        "restore_database": "evidenceops_restore",
    }


def main() -> None:
    payload = run_demo()
    report = {
        "date": datetime.now(UTC).isoformat(),
        "mock_demo_outcome": payload.get("outcome"),
        "postgres": _postgres_drill(),
    }
    out = Path("var/restore-drill.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
