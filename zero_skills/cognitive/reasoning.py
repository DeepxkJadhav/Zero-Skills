# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 4 (Analytical Reasoning) and Layer 5 (Dynamic Multi-Dimensional Evaluation)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from zero_skills.core.models import CognitiveState
from zero_skills.core.rules import ImmutableCoreRules
from zero_skills.dimensions import (
    AdversityDimension,
    CognitiveDimension,
    CreativeDimension,
    CulturalDimension,
    DigitalDimension,
    DimensionRouter,
    EmotionalDimension,
    IntellectualDimension,
    MoralDimension,
    PassionDimension,
    SocialDimension,
)


class AnalyticalAndMultiDimensionalLayer:
    """Executes Layer 4 analytical synthesis and Layer 5 selective dimension evaluation."""

    def __init__(
        self,
        workspace_root: Path,
        core_rules: ImmutableCoreRules | None = None,
    ) -> None:
        self._router = DimensionRouter(workspace_root=workspace_root)
        self._dimensions: Dict[str, CognitiveDimension] = {
            "IQ": IntellectualDimension(),
            "EQ": EmotionalDimension(),
            "SQ": SocialDimension(),
            "AQ": AdversityDimension(),
            "Creative-CQ": CreativeDimension(),
            "Cultural-CQ": CulturalDimension(),
            "MQ": MoralDimension(core_rules=core_rules),
            "PQ": PassionDimension(),
            "DQ": DigitalDimension(workspace_root=workspace_root),
        }

    def analyze_and_evaluate(
        self,
        state: CognitiveState,
        forced_dimensions: List[str] | None = None,
    ) -> CognitiveState:
        selected = forced_dimensions or self._router.select_dimensions(state)
        state.active_dimensions = list(selected)

        reports: Dict[str, Dict[str, object]] = {}
        all_warnings: List[str] = []
        for dim_name in selected:
            processor = self._dimensions.get(dim_name)
            if processor is None:
                continue
            rep = processor.evaluate(state)
            reports[dim_name] = dict(rep.outputs)
            all_warnings.extend(rep.warnings)

        state.dimension_reports = reports

        # Layer 4 synthesis combining memory context + analytical dimension findings
        mem = state.memory_snapshot
        unverified_count = len(mem.get("unverified_claims", []))
        prior_fail_count = len(mem.get("prior_failures", []))
        ambiguity = state.comprehension.ambiguity_score if state.comprehension else 0.5
        iq_out = reports.get("IQ", {})
        contradictions = iq_out.get("contradictions", [])
        causal_warnings = iq_out.get("causal_warnings", [])

        uncertainty = min(
            0.95,
            round(
                0.15
                + 0.45 * ambiguity
                + (0.60 if contradictions else 0.0)
                + (0.1 if unverified_count > 0 else 0.0)
                + (0.1 if prior_fail_count > 0 else 0.0),
                3,
            ),
        )

        state.analysis = {
            "dependencies": iq_out.get("dependencies", []),
            "subgoals": iq_out.get("subgoals", []),
            "contradictions": contradictions,
            "causal_warnings": causal_warnings,
            "warnings": all_warnings,
            "estimated_uncertainty": uncertainty,
            "failure_points": [
                *(["Loop risk on repeated failures"] if reports.get("AQ", {}).get("loop_detected") else []),
                *(["Missing premises or ambiguity"] if ambiguity >= 0.5 else []),
                *(["Hard safety/moral veto"] if reports.get("MQ", {}).get("hard_veto") else []),
            ],
        }
        return state
