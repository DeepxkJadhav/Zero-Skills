# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""E. Creative Intelligence (Creative-CQ): divergent/convergent ideation, analogies, and design thinking."""

from __future__ import annotations

from typing import Any, Dict, List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class CreativeDimension(CognitiveDimension):
    """Generates and converges original design/solution concepts across cross-domain analogies."""

    name = "Creative-CQ"

    _ANALOGY_BANK: Dict[str, str] = {
        "dashboard": "Flight-deck telemetry cockpit: prioritize anomaly alerts first, progressive drill-down second.",
        "observability": "Medical vital-signs monitor: separate live pulse signals from historical diagnostic traces.",
        "architecture": "Microkernel + modular plugins: keep core invariants minimal and isolate replaceable extensions.",
        "workflow": "Assembly-line quality gates: fail fast at typed stage boundaries with reversible checkpoints.",
        "interface": "Progressive disclosure workbench: reveal clean primary action, keep advanced controls inspectable.",
    }

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        lower = text.lower()
        constraints = list(state.comprehension.explicit_constraints) if state.comprehension else []

        analogies = [desc for key, desc in self._ANALOGY_BANK.items() if key in lower]
        if not analogies:
            analogies = [self._ANALOGY_BANK["architecture"], self._ANALOGY_BANK["workflow"]]

        focus_topic = text.strip()[:60]
        constraint_note = (
            f" honoring constraints [{', '.join(constraints)}]"
            if constraints
            else ""
        )

        # Divergent phase: generate 3 distinct task-adapted architectural/design concepts
        divergent_concepts: List[Dict[str, Any]] = [
            {
                "id": "concept_modular_minimal",
                "title": f"Minimalist Core + Progressive Drill-Down ({focus_topic})",
                "approach": (
                    f"Single clean overview surface for '{focus_topic}' with deterministic filtering"
                    f"{constraint_note}."
                ),
                "feasibility": 0.92,
                "simplicity": 0.90,
                "originality": 0.65,
                "reversibility": 0.95,
            },
            {
                "id": "concept_adaptive_telemetry",
                "title": f"Telemetry-Driven Adaptive Workbench ({focus_topic})",
                "approach": (
                    f"Combines live execution trace DAG, epistemic confidence indicators, and failure alerts for "
                    f"'{focus_topic}'{constraint_note}."
                ),
                "feasibility": 0.85,
                "simplicity": 0.72,
                "originality": 0.88,
                "reversibility": 0.88,
            },
            {
                "id": "concept_sandbox_prototype",
                "title": f"Interactive Dual-Mode Prototype + Verification Harness ({focus_topic})",
                "approach": (
                    f"Pairs visual prototype generation with automated schema and layout assertions for "
                    f"'{focus_topic}'{constraint_note}."
                ),
                "feasibility": 0.80,
                "simplicity": 0.68,
                "originality": 0.84,
                "reversibility": 0.92,
            },
        ]

        # Convergent scoring balancing feasibility, simplicity, originality, and reversibility
        for concept in divergent_concepts:
            concept["composite_score"] = round(
                0.30 * concept["feasibility"]
                + 0.25 * concept["simplicity"]
                + 0.25 * concept["originality"]
                + 0.20 * concept["reversibility"],
                4,
            )
        ranked = sorted(divergent_concepts, key=lambda c: c["composite_score"], reverse=True)
        selected = ranked[0]

        prototype_steps = [
            "1. Define objective & user constraints via design-thinking frame.",
            f"2. Draft rapid reversible prototype of '{selected['title']}'.",
            "3. Verify structure, edge cases, and usability against explicit constraints.",
        ]

        return DimensionReport(
            dimension=self.name,
            activated_reason="Original solution generation, ideation, or design synthesis requested.",
            outputs={
                "analogies": analogies,
                "divergent_concepts": ranked,
                "selected_concept": selected,
                "design_constraints_considered": constraints,
                "prototype_plan": prototype_steps,
            },
            warnings=[],
            recommendations=[
                f"Converged on '{selected['title']}' (score={selected['composite_score']}).",
                "Validate prototype against real user constraints before full build.",
            ],
        )
