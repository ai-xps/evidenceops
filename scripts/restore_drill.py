"""Local restore drill: mock demo plus optional Postgres dump into a clean database."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from evidenceops.demo import run_demo


def _host_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PGPASSWORD", "evidenceops")
    return env


def _dump_sql() -> tuple[str, str]:
    """Return dump text and the method that produced it.

    Prefer a host connection to Compose port 5433. In some Docker Desktop
    setups, `docker exec` reaches a different empty cluster than the published
    host port used by EvidenceOps.
    """

    host_dump = shutil.which("pg_dump")
    if host_dump:
        dumped = subprocess.run(
            [host_dump, "-h", "127.0.0.1", "-p", "5433", "-U", "evidenceops", "evidenceops"],
            capture_output=True,
            text=True,
            check=False,
            env=_host_env(),
        )
        if dumped.returncode == 0 and "CREATE TABLE" in dumped.stdout:
            return dumped.stdout, "host_pg_dump"
    container = os.getenv("EVIDENCEOPS_POSTGRES_CONTAINER", "09-evidenceops-postgres-1")
    dumped = subprocess.run(
        ["docker", "exec", container, "pg_dump", "-U", "evidenceops", "evidenceops"],
        capture_output=True,
        text=True,
        check=False,
    )
    if dumped.returncode != 0:
        return "", "unavailable"
    return dumped.stdout, "docker_exec"


def _psql(database: str, sql: str | None = None, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    host_psql = shutil.which("psql")
    if host_psql:
        command = [host_psql, "-h", "127.0.0.1", "-p", "5433", "-U", "evidenceops", "-d", database]
        if sql:
            command.extend(["-c", sql])
        return subprocess.run(
            command,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            env=_host_env(),
        )
    container = os.getenv("EVIDENCEOPS_POSTGRES_CONTAINER", "09-evidenceops-postgres-1")
    command = ["docker", "exec"]
    if stdin is not None:
        command.append("-i")
    command.extend([container, "psql", "-U", "evidenceops", "-d", database])
    if sql:
        command.extend(["-c", sql])
    return subprocess.run(command, input=stdin, capture_output=True, text=True, check=False)


def _postgres_drill() -> dict:
    dump_path = Path("var/evidenceops-restore.sql")
    dump_path.parent.mkdir(parents=True, exist_ok=True)
    dump_sql, method = _dump_sql()
    if not dump_sql:
        return {"status": "skipped", "reason": "pg_dump unavailable"}
    dump_path.write_text(dump_sql, encoding="utf-8")
    _psql("postgres", "DROP DATABASE IF EXISTS evidenceops_restore;")
    created = _psql("postgres", "CREATE DATABASE evidenceops_restore;")
    if created.returncode != 0:
        return {"status": "failed", "reason": "could not create restore database", "method": method}
    restore = _psql("evidenceops_restore", stdin=dump_sql)
    tables = _psql(
        "evidenceops_restore",
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';",
    )
    table_count = (tables.stdout or "").strip()
    ok = restore.returncode == 0 and "CREATE TABLE" in dump_sql
    return {
        "status": "ok" if ok else "failed",
        "method": method,
        "dump_bytes": dump_path.stat().st_size,
        "table_count_query": table_count,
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
