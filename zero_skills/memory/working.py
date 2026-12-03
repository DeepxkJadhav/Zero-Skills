# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Ephemeral working memory for active task context and temporary observations."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class _WorkingEntry:
    value: Any
    expires_at: Optional[float]
    provenance: str = "temporary"


class WorkingMemory:
    """In-memory ephemeral store for active task scratchpad and transient observations."""

    def __init__(self, default_ttl_seconds: Optional[float] = None) -> None:
        self._default_ttl = default_ttl_seconds
        self._store: Dict[str, _WorkingEntry] = {}
        self._trace: List[Dict[str, Any]] = []

    def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[float] = None,
        provenance: str = "temporary",
    ) -> None:
        ttl = self._default_ttl if ttl_seconds is None else ttl_seconds
        expires_at = None if ttl is None else (time.monotonic() + ttl)
        self._store[key] = _WorkingEntry(value=value, expires_at=expires_at, provenance=provenance)

    def get(self, key: str, default: Any = None) -> Any:
        entry = self._store.get(key)
        if entry is None:
            return default
        if entry.expires_at is not None and time.monotonic() > entry.expires_at:
            del self._store[key]
            return default
        return entry.value

    def append_trace(self, event_type: str, detail: Dict[str, Any]) -> None:
        self._trace.append({"event_type": event_type, "detail": dict(detail), "ts": time.time()})

    def snapshot(self) -> Dict[str, Any]:
        """Return all non-expired keys without modifying persistent memory."""
        now = time.monotonic()
        active: Dict[str, Any] = {}
        expired: List[str] = []
        for key, entry in self._store.items():
            if entry.expires_at is not None and now > entry.expires_at:
                expired.append(key)
            else:
                active[key] = {"value": entry.value, "provenance": entry.provenance}
        for key in expired:
            del self._store[key]
        return {"entries": active, "trace": list(self._trace)}

    def clear(self) -> None:
        self._store.clear()
        self._trace.clear()
