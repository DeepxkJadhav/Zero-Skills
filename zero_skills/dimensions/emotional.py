# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""B. Emotional Intelligence (EQ): expressed signal recognition & calibrated response style."""

from __future__ import annotations

import re
from typing import Dict, List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class EmotionalDimension(CognitiveDimension):
    """Recognizes expressed emotional cues without distorting facts or inferring unverified inner feelings."""

    name = "EQ"

    _SIGNAL_LEXICON: Dict[str, tuple[str, ...]] = {
        "frustration": ("frustrated", "frustrating", "annoying", "broken", "nothing is working", "fed up", "stuck"),
        "urgency": ("urgent", "asap", "immediately", "right now", "deadline", "emergency", "critical"),
        "uncertainty": ("confused", "unsure", "not sure", "unclear", "don't know", "lost", "help"),
        "disappointment": ("disappointed", "let down", "failed again", "regret", "unfortunate"),
        "excitement": ("excited", "awesome", "great news", "thrilled", "amazing", "love this", "congratulations"),
    }

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        lower = text.lower()
        expressed: Dict[str, List[str]] = {}
        for emotion, markers in self._SIGNAL_LEXICON.items():
            matched = [m for m in markers if re.search(rf"\b{re.escape(m)}\b", lower)]
            if matched:
                expressed[emotion] = matched

        has_problem_cue = any(
            re.search(rf"\b{k}\b", lower) for k in ("error", "bug", "deploy", "fix", "build", "failing", "urgent", "asap")
        )
        if (text.count("!") >= 2 or any(w.isupper() and len(w) >= 4 for w in text.split())) and (
            "excitement" not in expressed or has_problem_cue
        ):
            expressed.setdefault("urgency", []).append("punctuation/caps_emphasis")

        high_urgency = "urgency" in expressed or "frustration" in expressed
        prioritize_practical = high_urgency or any(
            re.search(rf"\b{k}\b", lower) for k in ("error", "bug", "deploy", "fix", "build", "failing")
        )

        if "frustration" in expressed and prioritize_practical:
            tone = "calm_concise_solution_first"
        elif "disappointment" in expressed:
            tone = "empathetic_and_grounded"
        elif "uncertainty" in expressed:
            tone = "patient_clarifying"
        elif "excitement" in expressed:
            tone = "constructive_grounded"
        else:
            tone = "neutral_respectful"

        recommendations = [
            f"Use '{tone}' communication register.",
            "Acknowledge expressed situation briefly if relevant without guessing unstated inner feelings.",
            "Maintain strict factual accuracy; never soften or alter technical/truth assessments to appease emotion.",
        ]
        if prioritize_practical:
            recommendations.insert(0, "Prioritize immediate practical unblocking over lengthy emotional reassurance.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Emotional tone, urgency, or interpersonal communication cues detected.",
            outputs={
                "expressed_signals": expressed,
                "tone_directive": tone,
                "prioritize_practical_action": prioritize_practical,
                "factual_accuracy_invariant": True,
                "unverified_internal_state_disclaimer": (
                    "Observed textual cues only; internal emotional state cannot be assumed as verified fact."
                ),
            },
            warnings=[],
            recommendations=recommendations,
        )
