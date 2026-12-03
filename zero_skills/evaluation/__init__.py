# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Evaluation and quality assurance framework for Zero-Skills."""

from zero_skills.evaluation.comparison_analysis import analyze_comparison
from zero_skills.evaluation.comparison_store import ComparisonStore
from zero_skills.evaluation.comparison_ui import create_comparison_server, serve_comparison_ui
from zero_skills.evaluation.dual_mode import DualModeComparator, DualModeConfig, OllamaRuntimeClient, RuntimeCompletionClient
from zero_skills.evaluation.metrics import ScenarioOutcome, compute_evaluation_metrics
from zero_skills.evaluation.runner import EvaluationSuiteRunner
from zero_skills.evaluation.scenarios import build_all_17_scenarios

__all__ = [
    "ComparisonStore",
    "DualModeComparator",
    "DualModeConfig",
    "EvaluationSuiteRunner",
    "OllamaRuntimeClient",
    "RuntimeCompletionClient",
    "ScenarioOutcome",
    "analyze_comparison",
    "build_all_17_scenarios",
    "compute_evaluation_metrics",
    "create_comparison_server",
    "serve_comparison_ui",
]
