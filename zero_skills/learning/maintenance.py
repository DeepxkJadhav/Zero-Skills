# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Knowledge maintenance: contradiction repair, duplicate cleanup, and staleness audit."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance


class KnowledgeMaintenance:
    """Identifies outdated, contradictory, duplicated, or unreliable knowledge."""

    def audit(self, memory: MemoryManager, stale_age_hours: Optional[float] = 168.0) -> Dict[str, Any]:
        contradictions = memory.semantic.find_contradictions()
        all_claims = memory.semantic.query(keyword="", active_only=True, limit=1000)
        low_conf_unverified = [
            c
            for c in all_claims
            if c["provenance"] in (MemoryProvenance.TOLD.value, MemoryProvenance.HYPOTHESIS.value)
            and c["confidence"] < 0.6
        ]
        stale_claims: List[Dict[str, Any]] = []
        if stale_age_hours is not None:
            now = datetime.now(timezone.utc)
            cutoff_sec = float(stale_age_hours) * 3600.0
            for c in all_claims:
                if c["provenance"] == MemoryProvenance.VERIFIED.value:
                    continue
                raw_ts = str(c.get("updated_at") or c.get("created_at") or "")
                try:
                    dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    age_sec = (now - dt).total_seconds()
                    if age_sec > cutoff_sec:
                        stale_claims.append({**c, "age_hours": round(age_sec / 3600.0, 2)})
                except ValueError:
                    continue

        unresolved_verified_conflicts = [
            conflict
            for conflict in contradictions
            if sum(1 for r in conflict["records"] if r["provenance"] == MemoryProvenance.VERIFIED.value) >= 2
        ]
        recent_failures = memory.experience.recent_failures(limit=20)
        return {
            "contradictions": contradictions,
            "unresolved_verified_conflicts": unresolved_verified_conflicts,
            "low_confidence_unverified": low_conf_unverified,
            "stale_claims": stale_claims,
            "recent_failure_count": len(recent_failures),
        }

    def repair_contradictions(self, memory: MemoryManager) -> Dict[str, Any]:
        """Deactivate unverified conflicting facts whenever a verified fact exists; surface verified conflicts."""
        contradictions = memory.semantic.find_contradictions()
        deactivated: List[int] = []
        unresolved_verified: List[Dict[str, Any]] = []
        for conflict in contradictions:
            records = conflict["records"]
            verified_recs = [r for r in records if r["provenance"] == MemoryProvenance.VERIFIED.value]
            if not verified_recs:
                continue
            for r in records:
                if r["provenance"] != MemoryProvenance.VERIFIED.value:
                    memory.semantic.deactivate_fact(r["id"])
                    deactivated.append(r["id"])
            if len({r["object"] for r in verified_recs}) > 1:
                unresolved_verified.append(conflict)
        return {
            "deactivated_ids": deactivated,
            "deactivated_count": len(deactivated),
            "unresolved_verified_conflicts": unresolved_verified,
            "requires_reverification_count": len(unresolved_verified),
        }
