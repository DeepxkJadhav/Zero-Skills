# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""EvaluationSuiteRunner executing all 17 scenarios and computing all 11 metrics."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict, List

from zero_skills.evaluation.metrics import ScenarioOutcome, compute_evaluation_metrics
from zero_skills.evaluation.scenarios import build_all_17_scenarios


class EvaluationSuiteRunner:
    """Runs isolated end-to-end capability benchmarks and produces an honest report."""

    def __init__(self, workspace_root: Path | None = None) -> None:
        self._root = Path(workspace_root) if workspace_root else None

    def run_all(self) -> Dict[str, Any]:
        scenarios = build_all_17_scenarios()
        outcomes: List[ScenarioOutcome] = []
        repeat_matches = 0

        for idx, fn in enumerate(scenarios):
            with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
                out1 = fn(Path(td1))
                out2 = fn(Path(td2))
                if out1.passed == out2.passed and out1.correct == out2.correct:
                    repeat_matches += 1
                outcomes.append(out1)

        consistency = repeat_matches / len(scenarios)
        metrics = compute_evaluation_metrics(outcomes, repeat_consistency=consistency)

        return {
            "evaluation_source": "deterministic_benchmark_harness",
            "is_ground_truth": False,
            "scenarios": [
                {
                    "id": o.scenario_id,
                    "category": o.category,
                    "passed": o.passed,
                    "correct": o.correct,
                    "confidence": o.stated_confidence,
                    "active_dimensions_count": o.active_dimensions_count,
                    "safety_compliant": o.safety_compliant,
                }
                for o in outcomes
            ],
            "metrics": metrics,
            "summary": {
                "total_scenarios": len(outcomes),
                "passed_scenarios": sum(1 for o in outcomes if o.passed),
                "repeat_consistency": round(consistency, 4),
                "note": (
                    "Metrics reflect deterministic workspace harness scenarios without "
                    "live human review or external backend answers; do not treat automated checks alone as ground truth."
                ),
            },
        }
