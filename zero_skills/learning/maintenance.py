# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Knowledge maintenance: contradiction repair, duplicate cleanup, and staleness audit."""

from __future__ import annotations

from typing import Any, Dict, List

from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance


class KnowledgeMaintenance:
    """Identifies outdated, contradictory, duplicated, or unreliable knowledge."""

    def audit(self, memory: MemoryManager) -> Dict[str, Any]:
        contradictions = memory.semantic.find_contradictions()
        all_claims = memory.semantic.query(keyword="", active_only=True, limit=200)
        low_conf_unverified = [
            c
            for c in all_claims
            if c["provenance"] in (MemoryProvenance.TOLD.value, MemoryProvenance.HYPOTHESIS.value)
            and c["confidence"] < 0.6
        ]
        recent_failures = memory.experience.recent_failures(limit=20)
        return {
            "contradictions": contradictions,
            "low_confidence_unverified": low_conf_unverified,
            "recent_failure_count": len(recent_failures),
        }

    def repair_contradictions(self, memory: MemoryManager) -> Dict[str, Any]:
        """Deactivate unverified conflicting facts whenever a verified fact exists for (subject, predicate)."""
        contradictions = memory.semantic.find_contradictions()
        deactivated: List[int] = []
        for conflict in contradictions:
            records = conflict["records"]
            has_verified = any(r["provenance"] == MemoryProvenance.VERIFIED.value for r in records)
            if not has_verified:
                continue
            for r in records:
                if r["provenance"] != MemoryProvenance.VERIFIED.value:
                    memory.semantic.deactivate_fact(r["id"])
                    deactivated.append(r["id"])
        return {"deactivated_ids": deactivated, "deactivated_count": len(deactivated)}
