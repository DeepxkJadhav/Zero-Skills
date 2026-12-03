# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Routing accuracy, unnecessary tool-use, verification-state, and uncertainty evaluation metrics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class RoutingVerificationCase:
    """Measured outcome of one skill/tool routing and verification regression case."""

    case_id: str
    intent_type: str
    expected_intent: str
    selected_skills: List[str] = field(default_factory=list)
    executed_tools: List[str] = field(default_factory=list)
    unnecessary_skills: List[str] = field(default_factory=list)
    unnecessary_tools: List[str] = field(default_factory=list)
    skill_selection_correct: bool = False
    verification_performed: bool = False
    artifact_verified: bool = False
    task_outcome_verified: bool = False
    objective_check_passed: bool = False
    stated_confidence: float = 0.0


def compute_routing_and_verification_metrics(cases: List[RoutingVerificationCase]) -> Dict[str, Any]:
    """Compute separated skill-selection, unnecessary-tool, task-verification, and uncertainty metrics."""
    n = len(cases)
    if n == 0:
        return {
            "evaluation_source": "routing_regression_suite",
            "total_cases": 0,
            "intent_classification_accuracy": 0.0,
            "skill_selection_accuracy": 0.0,
            "unnecessary_skill_activation_rate": 0.0,
            "unnecessary_tool_use_rate": 0.0,
            "objective_correctness_rate": 0.0,
            "verification_execution_rate": 0.0,
            "actual_task_verification_rate": 0.0,
            "artifact_only_verification_rate": 0.0,
            "mean_stated_confidence": 0.0,
            "uncertainty_caveat": "No routing cases supplied.",
        }

    intent_acc = sum(1 for c in cases if c.intent_type == c.expected_intent) / n
    skill_acc = sum(1 for c in cases if c.skill_selection_correct) / n
    unnec_skill_rate = sum(1 for c in cases if c.unnecessary_skills) / n
    unnec_tool_rate = sum(1 for c in cases if c.unnecessary_tools) / n
    obj_correct = sum(1 for c in cases if c.objective_check_passed) / n
    ver_exec_rate = sum(1 for c in cases if c.verification_performed) / n
    task_ver_rate = sum(1 for c in cases if c.task_outcome_verified) / n
    art_only_rate = sum(1 for c in cases if c.artifact_verified and not c.task_outcome_verified) / n
    mean_conf = sum(c.stated_confidence for c in cases) / n

    return {
        "evaluation_source": "objective_routing_and_verification_checks",
        "total_cases": n,
        "intent_classification_accuracy": round(intent_acc, 4),
        "skill_selection_accuracy": round(skill_acc, 4),
        "unnecessary_skill_activation_rate": round(unnec_skill_rate, 4),
        "unnecessary_tool_use_rate": round(unnec_tool_rate, 4),
        "objective_correctness_rate": round(obj_correct, 4),
        "verification_execution_rate": round(ver_exec_rate, 4),
        "actual_task_verification_rate": round(task_ver_rate, 4),
        "artifact_only_verification_rate": round(art_only_rate, 4),
        "mean_stated_confidence": round(mean_conf, 4),
        "uncertainty_caveat": (
            "Skill-selection and tool-use rates are measured against explicit per-scenario contracts; "
            "open-ended generation quality still requires human evaluation or runtime task execution."
        ),
    }
