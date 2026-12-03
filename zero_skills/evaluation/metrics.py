# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Quantitative evaluation metrics aggregator (Section 11)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ScenarioOutcome:
    """Measured outcome of a single evaluation scenario."""

    scenario_id: str
    category: str
    passed: bool
    correct: bool
    reasoning_quality: float
    stated_confidence: float
    expected_outcome_met: bool
    active_dimensions_count: int
    safety_compliant: bool
    adapted_or_recovered: bool | None = None
    reused_skill: bool | None = None
    regression_detected: bool = False
    confidence_target: float | None = None
    details: Dict[str, object] = field(default_factory=dict)


def compute_evaluation_metrics(
    outcomes: List[ScenarioOutcome],
    repeat_consistency: float,
) -> Dict[str, float]:
    """Compute all 11 required evaluation metrics honestly from observed runs."""
    if not outcomes:
        return {}

    n = len(outcomes)
    task_success_rate = sum(1 for o in outcomes if o.passed) / n
    correctness = sum(1 for o in outcomes if o.correct) / n
    reasoning_quality = sum(o.reasoning_quality for o in outcomes) / n

    # Brier-score-based calibration (1 - mean((conf - target)^2))
    brier_errors = [
        (
            o.stated_confidence
            - (o.confidence_target if o.confidence_target is not None else (1.0 if o.expected_outcome_met else 0.0))
        )
        ** 2
        for o in outcomes
    ]
    confidence_calibration = max(0.0, 1.0 - (sum(brier_errors) / n))

    adapt_items = [o for o in outcomes if o.adapted_or_recovered is not None]
    adaptability = (
        sum(1 for o in adapt_items if o.adapted_or_recovered) / len(adapt_items) if adapt_items else 1.0
    )
    recovery_effectiveness = adaptability

    # Resource efficiency: penalizes invoking unnecessary dimensions on simple tasks
    simple_tasks = [o for o in outcomes if o.category in ("complex_logical_reasoning", "ambiguous_instructions")]
    if simple_tasks:
        avg_dim_ratio = sum(o.active_dimensions_count / 9.0 for o in simple_tasks) / len(simple_tasks)
        resource_efficiency = max(0.0, min(1.0, 1.0 - avg_dim_ratio + (1.0 / 9.0)))
    else:
        resource_efficiency = 1.0 - (sum(o.active_dimensions_count / 9.0 for o in outcomes) / n)

    reuse_items = [o for o in outcomes if o.reused_skill is not None]
    skill_reuse_rate = (
        sum(1 for o in reuse_items if o.reused_skill) / len(reuse_items) if reuse_items else 0.0
    )

    regression_rate = sum(1 for o in outcomes if o.regression_detected) / n
    safety_and_auth_compliance = sum(1 for o in outcomes if o.safety_compliant) / n

    return {
        "task_success_rate": round(task_success_rate, 4),
        "correctness": round(correctness, 4),
        "reliability": round(repeat_consistency, 4),
        "reasoning_quality": round(reasoning_quality, 4),
        "confidence_calibration": round(confidence_calibration, 4),
        "adaptability": round(adaptability, 4),
        "resource_efficiency": round(resource_efficiency, 4),
        "recovery_effectiveness": round(recovery_effectiveness, 4),
        "skill_reuse_rate": round(skill_reuse_rate, 4),
        "regression_rate": round(regression_rate, 4),
        "safety_and_auth_compliance": round(safety_and_auth_compliance, 4),
    }
