# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Unified MemoryManager coordinates Layer 3 retrieval across all memory stores."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional

from zero_skills.memory.stores import (
    ExperienceMemory,
    MemoryProvenance,
    PreferenceMemory,
    ProceduralMemory,
    SemanticMemory,
    _init_schema,
)
from zero_skills.memory.working import WorkingMemory


class MemoryManager:
    """Coordinates Working, Experience, Procedural, Semantic, and Preference stores."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = Path(db_path) if db_path else None
        if self._db_path is not None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        else:
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        _init_schema(self._conn)
        self.working = WorkingMemory()
        self.experience = ExperienceMemory(self._conn)
        self.procedural = ProceduralMemory(self._conn)
        self.semantic = SemanticMemory(self._conn)
        self.preferences = PreferenceMemory(self._conn)

    def retrieve_for_task(self, query: str, domain: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve relevant knowledge while strictly separating verified facts from assumptions."""
        sem_items = self.semantic.query(keyword=query, active_only=True, limit=30)
        verified_facts = [
            s for s in sem_items if s["provenance"] == MemoryProvenance.VERIFIED.value
        ]
        unverified_claims = [
            s for s in sem_items if s["provenance"] != MemoryProvenance.VERIFIED.value
        ]
        procedures = self.procedural.list_procedures(domain=domain)
        experiences = self.experience.query(keyword=query, domain=domain, limit=15)
        prior_failures = [e for e in experiences if not e["success"]]
        prior_successes = [e for e in experiences if e["success"]]
        conflicts = self.semantic.find_contradictions()

        return {
            "working": self.working.snapshot(),
            "verified_facts": verified_facts,
            "unverified_claims": unverified_claims,
            "procedures": procedures,
            "prior_successes": prior_successes,
            "prior_failures": prior_failures,
            "contradictions": conflicts,
            "preferences": self.preferences.list_preferences(),
        }

    def close(self) -> None:
        self._conn.close()
