# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""C. Social Intelligence (SQ): stakeholders, expectations, conflict dynamics, and boundaries."""

from __future__ import annotations

import re
from typing import List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class SocialDimension(CognitiveDimension):
    """Models interpersonal context, stakeholder effects, commitments, and conflict resolution."""

    name = "SQ"

    _STAKEHOLDER_TERMS = (
        "teammate",
        "colleague",
        "client",
        "customer",
        "manager",
        "team",
        "user",
        "reviewer",
        "stakeholder",
        "partner",
    )

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        lower = text.lower()
        stakeholders: List[str] = list(state.comprehension.stakeholders) if state.comprehension else []
        for term in self._STAKEHOLDER_TERMS:
            if re.search(rf"\b{re.escape(term)}\b", lower) and term not in stakeholders:
                stakeholders.append(term)

        conflict_detected = any(
            k in lower for k in ("disagree", "conflict", "argument", "pushback", "tension", "blame", "escalat")
        )
        negotiation_context = any(k in lower for k in ("negotiat", "compromise", "deadline", "scope", "tradeoff"))

        if "client" in stakeholders or "manager" in stakeholders:
            audience_framing = "professional_diplomatic_accountable"
        elif "teammate" in stakeholders or "colleague" in stakeholders:
            audience_framing = "collaborative_constructive_direct"
        else:
            audience_framing = "clear_respectful_transparent"

        social_consequences: List[str] = []
        if conflict_detected:
            social_consequences.append("Blaming or dismissive language can damage team trust and block alignment.")
        if "client" in stakeholders:
            social_consequences.append("Overpromising or hiding uncertainty risks client trust and commitment breaches.")
        if not social_consequences and stakeholders:
            social_consequences.append("Action affects expectations and coordination among named stakeholders.")

        boundary_checks = [
            "Respect conversational and organizational boundaries; do not impersonate or send messages without approval."
        ]

        recommendations = [
            f"Frame communication as '{audience_framing}'.",
            "Separate technical disagreement from personal attribution; propose shared objective criteria.",
        ]
        if negotiation_context:
            recommendations.append("Clarify non-negotiable constraints vs flexible options before proposing tradeoffs.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Interpersonal, stakeholder, conflict, or audience-framing considerations present.",
            outputs={
                "stakeholders": stakeholders,
                "conflict_detected": conflict_detected,
                "negotiation_context": negotiation_context,
                "audience_framing": audience_framing,
                "social_consequences": social_consequences,
                "boundary_checks": boundary_checks,
            },
            warnings=["Interpersonal conflict detected; evaluate second-order trust impact."] if conflict_detected else [],
            recommendations=recommendations,
        )
