# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Creative & design modular skills."""

from __future__ import annotations

from typing import Any, Dict, List

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class UIUXArchitectureDesignSkill(BaseSkill):
    """Designs structured, accessible, constraint-aware UI/UX specifications."""

    definition = SkillDefinition(
        name="ui-ux-architecture-design",
        purpose="Translate user goals and constraints into structured UI/UX layout, components, and interaction specs.",
        description_and_activation=(
            "UI/UX & product architecture design skill. Activate for dashboard, interface, web UI, or UX design tasks."
        ),
        required_knowledge=["Information hierarchy", "Accessibility (contrast/WCAG)", "Responsive grids", "UX states"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["Objective specifies target interface or user workflow"],
        execution_procedure=[
            "Consume upstream problem decomposition subgoals and constraints if available.",
            "Define primary information hierarchy and layout regions (header, telemetry, detail, controls).",
            "Specify interactive states (loading, empty, error, active) and accessibility checks.",
            "Emit machine-readable component blueprint for downstream implementation skill.",
        ],
        available_tools=["workspace_inspect", "artifact_writer"],
        decision_rules=[
            "Enforce explicit user constraints (e.g., responsive, high contrast) as hard layout requirements.",
            "Keep primary views scannable via progressive disclosure rather than visual clutter.",
        ],
        quality_criteria=["Layout regions, components, interaction states, and a11y checks present"],
        verification_procedure=["Verify blueprint contains non-empty layout_regions, components, and a11y_rules"],
        common_failure_cases=["Missing user domain context leading to generic layout"],
        recovery_procedures=["Produce modular grid baseline with explicit clarifying assumptions"],
        learning_mechanisms=["Track design review pass rate and downstream implementation alignment"],
        example_tasks=["Design a modern observability dashboard for an application"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine::test_multi_skill_orchestration_chains_structured_outputs"],
        domain="design",
        triggers=["design", "dashboard", "ui", "ux", "interface", "layout", "frontend", "prototype"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        constraints = list(skill_input.context.get("constraints", []))
        decomp = skill_input.upstream_outputs.get("problem-decomposition", {})
        subgoals = decomp.get("subgoals", [])
        if not constraints and decomp.get("constraints"):
            constraints = list(decomp["constraints"])

        layout_regions = [
            {"id": "top_status_bar", "role": "Global system health, active task status, and filter controls"},
            {"id": "kpi_summary_strip", "role": "High-signal metric cards with trend deltas and calibrated bounds"},
            {"id": "primary_workspace", "role": "Interactive timeline / execution DAG / live diagnostic table"},
            {"id": "inspector_drawer", "role": "Progressive-disclosure detail view for epistemic & trace inspection"},
        ]
        components = [
            "StatusBadge",
            "MetricCard",
            "ExecutionTraceGraph",
            "ConstraintAlertBanner",
            "DetailInspectorPanel",
        ]
        a11y_rules = [
            "Minimum 4.5:1 text contrast ratio across surface tokens",
            "Full keyboard focus navigation & ARIA landmarks for every region",
            "Responsive breakpoints for desktop (>=1200px), tablet (>=768px), and mobile (<768px)",
        ]

        out = SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=f"Designed UI/UX architecture with {len(layout_regions)} regions and {len(components)} components.",
            artifacts={
                "objective": skill_input.objective,
                "constraints_applied": constraints,
                "upstream_subgoal_count": len(subgoals),
                "layout_regions": layout_regions,
                "components": components,
                "interaction_states": ["loading", "empty", "populated", "error_with_recovery"],
                "a11y_rules": a11y_rules,
            },
            verified=False,
            skill_artifact_verified=False,
            user_task_outcome_verified=False,
            verification_performed=False,
            verification_evidence=[],
            verification_notes="Conceptual UI/UX architecture produced; no visual/browser verification executed.",
        )
        out.verified = self.verify(out)
        return out
