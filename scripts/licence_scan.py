"""Fail if licensed SNOMED artefacts appear in the public trees."""

from __future__ import annotations

import sys
from pathlib import Path

ROOTS = [
    Path(__file__).resolve().parents[1],
    Path(__file__).resolve().parents[2] / "07-agent-reliability-benchmark",
]
SKIP = {".git", ".venv", ".terraform", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", "var", "results"}
FORBIDDEN_NAMES = (
    "acs-map.json",
    "uk_sct2cl",
    "snomedct_uk",
    "snomedct_internationalrf2",
)
FORBIDDEN_SNIPPETS = (
    "uk_sct2cl_",
)


def main() -> int:
    hits: list[str] = []
    for root in ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if any(part in SKIP for part in path.parts):
                continue
            name = path.name.lower()
            if any(token in name for token in FORBIDDEN_NAMES):
                hits.append(str(path))
                continue
            if path.suffix.lower() == ".zip" and "sct" in name:
                hits.append(str(path))
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            if not path.is_file() or path.suffix.lower() not in {".py", ".md", ".yml", ".yaml", ".json", ".tf", ".txt", ".toml"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            lowered = text.lower()
            if any(snippet in lowered for snippet in FORBIDDEN_SNIPPETS):
                hits.append(f"{path}: licensed map snippet")
    if hits:
        print("licence scan failed:")
        for hit in hits:
            print(hit)
        return 1
    print("licence scan passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
