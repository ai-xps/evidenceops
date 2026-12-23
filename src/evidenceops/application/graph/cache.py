"""Provenance-aware cache for deterministic retrieval and terminology only."""

from __future__ import annotations

import time
from typing import Any


class ProvenanceCache:
    """In-process TTL cache. Keys always include tenant and source version."""

    def __init__(self, ttl_seconds: int = 300) -> None:
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self.hits = 0
        self.misses = 0

    def make_key(
        self,
        *,
        tenant_id: str,
        tool: str,
        version: str,
        query: str,
        config_hash: str,
    ) -> str:
        normalised = " ".join(query.lower().split())
        return f"{tenant_id}|{tool}|{version}|{normalised}|{config_hash}"

    def get(self, key: str) -> Any | None:
        item = self._store.get(key)
        if item is None:
            self.misses += 1
            return None
        expires, value = item
        if expires < time.time():
            self._store.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        return value

    def put(self, key: str, value: Any) -> None:
        self._store[key] = (time.time() + self.ttl_seconds, value)
