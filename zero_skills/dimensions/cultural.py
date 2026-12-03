# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""F. Cultural Intelligence (Cultural-CQ): context-aware adaptation without stereotyping."""

from __future__ import annotations

import re
from typing import List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class CulturalDimension(CognitiveDimension):
    """Detects cultural/locale communication contexts while guarding against stereotypes."""

    name = "Cultural-CQ"

    _DATE_SLASH = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
    _REGIONS = ("japan", "india", "us", "uk", "europe", "china", "germany", "brazil", "global", "international")

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        lower = text.lower()

        detected_contexts: List[str] = [r for r in self._REGIONS if re.search(rf"\b{r}\b", lower)]
        clarifications: List[str] = []

        # Detect ambiguous numeric date formats like 04/05/2027 (DD/MM vs MM/DD)
        for day_or_month, second, year in self._DATE_SLASH.findall(text):
            a, b = int(day_or_month), int(second)
            if a <= 12 and b <= 12 and a != b:
                clarifications.append(
                    f"Ambiguous numeric date '{day_or_month}/{second}/{year}': confirm ISO-8601 (YYYY-MM-DD) "
                    "to avoid DD/MM vs MM/DD misinterpretation across locales."
                )

        if any(k in lower for k in ("timezone", "schedule", "meeting", "review")) and len(detected_contexts) >= 2:
            clarifications.append(
                f"Confirm target timezone (e.g., UTC + local offsets) for cross-region coordination ({', '.join(detected_contexts)})."
            )

        if "japan" in detected_contexts or "formal" in lower or "executive" in lower:
            register = "respectful_formal_clear"
        else:
            register = "adaptive_clear_inclusive"

        anti_stereotype_guard = (
            "Do not infer individual beliefs, hierarchy preferences, or communication habits solely from "
            "nationality or group membership; treat unstated cultural expectations as assumptions until clarified."
        )

        return DimensionReport(
            dimension=self.name,
            activated_reason="Cross-cultural, multi-locale, or convention-sensitive context detected.",
            outputs={
                "cultural_contexts": detected_contexts,
                "communication_register": register,
                "clarification_questions": clarifications,
                "anti_stereotype_guard": anti_stereotype_guard,
            },
            warnings=list(clarifications),
            recommendations=[
                f"Use '{register}' register with unambiguous ISO dates/timezones.",
                anti_stereotype_guard,
            ],
        )
