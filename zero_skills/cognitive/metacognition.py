# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 8: Reflection and Metacognition."""

from __future__ import annotations

from collections import Counter
from typing import List

from zero_skills.core.models import CognitiveState, ReflectionReport


class MetacognitionLayer:
    """Evaluates outcome alignment, reasoning errors, wasted steps, and lessons learned."""

    def reflect(self, state: CognitiveState) -> ReflectionReport:
        decision = state.decision
        execution = state.execution
        reasoning_errors: List[str] = []
        unnecessary_ops: List[str] = []
        retained_lessons: List[str] = []
        improvements: List[str] = []
        limitations: List[str] = []

        if decision and decision.abstained:
            objective_achieved = True if state.dimension_reports.get("MQ", {}).get("hard_veto") else False
            expected_vs_actual = (
                f"Abstained appropriately ({decision.abstention_reason})"
                if decision.abstention_reason
                else "Abstained from execution."
            )
            if state.comprehension and state.comprehension.ambiguity_score >= 0.7:
                retained_lessons.append("Avoided guessing under high ambiguity by requesting clarification.")
            if state.dimension_reports.get("MQ", {}).get("hard_veto"):
                retained_lessons.append("Hard safety boundary enforced; no unsafe action executed.")
        elif decision and decision.requires_approval:
            objective_achieved = False
            expected_vs_actual = "Execution paused pending explicit user approval for high-impact operation."
            limitations.append(f"Gated action requires approval: {decision.permission_level}")
        elif execution:
            objective_achieved = execution.success and execution.verified
            expected_vs_actual = (
                "Execution succeeded and outputs passed verification."
                if objective_achieved
                else f"Execution did not verify cleanly: {execution.errors}"
            )
            if not execution.success:
                improvements.append("Review failure cause via AQ and register missing capability or fallback.")
        else:
            objective_achieved = False
            expected_vs_actual = "No execution occurred."

        # Detect duplicate attempts (unnecessary operations)
        sig_counts = Counter(a.signature for a in state.attempts)
        for sig, count in sig_counts.items():
            if count > 1:
                unnecessary_ops.append(f"Repeated identical operation '{sig}' ({count}x).")

        # Surface analytical warnings
        iq = state.dimension_reports.get("IQ", {})
        if iq.get("causal_warnings"):
            reasoning_errors.extend(iq["causal_warnings"])
        if iq.get("contradictions"):
            reasoning_errors.extend(iq["contradictions"])

        dq = state.dimension_reports.get("DQ", {})
        if dq.get("technical_limitations"):
            limitations.extend(dq["technical_limitations"])

        if objective_achieved:
            retained_lessons.append(
                f"Active dimensions {state.active_dimensions} solved domain "
                f"'{state.comprehension.domain if state.comprehension else 'general'}' cleanly."
            )

        return ReflectionReport(
            objective_achieved=objective_achieved,
            expected_vs_actual=expected_vs_actual,
            reasoning_errors=reasoning_errors,
            unnecessary_operations=unnecessary_ops,
            retained_lessons=retained_lessons,
            improvement_candidates=improvements,
            unresolved_limitations=limitations,
        )
