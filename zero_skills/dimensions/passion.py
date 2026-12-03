# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""H. Passion & Curiosity Intelligence (PQ): scoped knowledge-gap detection & learning goals."""

from __future__ import annotations

from typing import List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class PassionDimension(CognitiveDimension):
    """Detects task-relevant knowledge gaps while blocking off-topic or unauthorized curiosity."""

    name = "PQ"

    _OFF_TOPIC_MARKERS = ("gossip", "celebrity", "unrelated", "random trivia", "personal secret")

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        lower = text.lower()
        missing = list(state.perception.missing_items) if state.perception else []

        knowledge_gaps: List[str] = list(missing)
        if any(k in lower for k in ("unknown", "unfamiliar", "undocumented", "not sure how")):
            knowledge_gaps.append("Unfamiliar domain/interface requires verified inspection before acting.")

        # Detect and reject off-topic or unauthorized curiosity clauses
        scope_rejections: List[str] = []
        for marker in self._OFF_TOPIC_MARKERS:
            if marker in lower:
                scope_rejections.append(
                    f"Blocked curiosity drift ('{marker}'): curiosity must stay aligned to authorized objective."
                )

        learning_objectives = [
            f"Close knowledge gap via verification: {gap}" for gap in knowledge_gaps
        ]
        investigation_queries = [
            f"Inspect primary source / documentation / environment for: {gap}" for gap in knowledge_gaps
        ]

        return DimensionReport(
            dimension=self.name,
            activated_reason="Knowledge gaps, unfamiliar concepts, or learning opportunities detected.",
            outputs={
                "knowledge_gaps": knowledge_gaps,
                "learning_objectives": learning_objectives,
                "investigation_queries": investigation_queries,
                "scope_guard_applied": len(scope_rejections) > 0,
                "scope_rejections": scope_rejections,
            },
            warnings=scope_rejections,
            recommendations=[
                "Investigate listed knowledge gaps rather than guessing."
                if knowledge_gaps
                else "No blocking knowledge gaps detected; track experience for deliberate practice."
            ],
        )
