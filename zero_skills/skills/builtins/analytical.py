# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Analytical & problem-solving modular skills."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class ProblemDecompositionSkill(BaseSkill):
    """Breaks complex goals into ordered, dependency-tracked subgoals."""

    definition = SkillDefinition(
        name="problem-decomposition",
        purpose="Decompose complex objectives into ordered subgoals, dependencies, and risk checkpoints.",
        description_and_activation=(
            "Analytical decomposition skill. Activate when tasks have multiple stages, constraints, or dependencies."
        ),
        required_knowledge=["Dependency ordering", "Scope isolation", "Failure mode identification"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["Objective text is non-empty"],
        execution_procedure=[
            "Extract discrete goal clauses and explicit constraints from objective.",
            "Map sequential and prerequisite dependencies between subgoals.",
            "Identify missing specifications or high-risk bottlenecks.",
            "Emit ordered execution stages for downstream skills.",
        ],
        available_tools=["structured_data"],
        decision_rules=[
            "Prefer smallest independently verifiable subgoals.",
            "Surface missing constraints before committing downstream implementation.",
        ],
        quality_criteria=["At least one concrete subgoal produced", "No cyclic dependencies"],
        verification_procedure=["Verify subgoals list is non-empty and dependency edges reference valid IDs"],
        common_failure_cases=["Single vague sentence with no explicit action clauses"],
        recovery_procedures=["Fallback to standard Discover -> Design -> Implement -> Verify decomposition"],
        learning_mechanisms=["Track whether downstream skills required unplanned extra steps"],
        example_tasks=["Design a modern observability dashboard for an application"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="analytical",
        triggers=["decompose", "break down", "architecture", "design", "complex", "multi-step"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        obj = skill_input.objective.strip()
        if not obj:
            return SkillOutput(self.definition.name, False, "Empty objective", error="Empty objective")

        raw_parts = [
            p.strip(" .")
            for p in re.split(r"\b(?:and then|then|followed by|and)\b|;", obj, flags=re.IGNORECASE)
            if len(p.strip(" .")) >= 4
        ]
        if len(raw_parts) <= 1:
            subgoals = [
                f"Clarify requirements & constraints for: {obj}",
                f"Design modular architecture for: {obj}",
                f"Implement verified deliverable for: {obj}",
                f"Test and validate outcomes for: {obj}",
            ]
        else:
            subgoals = raw_parts

        stages = [
            {"id": f"SG-{i}", "description": sg, "depends_on": [] if i == 1 else [f"SG-{i - 1}"]}
            for i, sg in enumerate(subgoals, 1)
        ]
        constraints = list(skill_input.context.get("constraints", []))
        out = SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=f"Decomposed objective into {len(stages)} ordered subgoals.",
            artifacts={"subgoals": stages, "constraints": constraints},
            verified=False,
            skill_artifact_verified=False,
            user_task_outcome_verified=False,
            verification_performed=False,
            verification_evidence=[],
            verification_notes="Structural subgoal decomposition produced; no automated verification executed.",
        )
        out.verified = self.verify(out)
        return out


class RootCauseAnalysisSkill(BaseSkill):
    """Performs evidence-based root-cause analysis from error traces and numeric metrics."""

    definition = SkillDefinition(
        name="root-cause-analysis",
        purpose="Diagnose root causes from observed errors, attempts, and quantitative metrics.",
        description_and_activation=(
            "Root-cause diagnostic skill. Activate when errors, regressions, or anomalies need diagnosis."
        ),
        required_knowledge=["Causal vs correlational reasoning", "Fault classification", "Hypothesis falsification"],
        required_inputs=["objective", "error_message or values"],
        preconditions_and_dependencies=["At least one error observation or metric series"],
        execution_procedure=[
            "Collect observed error messages, attempt history, and quantitative series.",
            "Run structured_data statistics when numeric observations are provided.",
            "Separate proximate symptoms from underlying root cause candidates.",
            "Rank candidate causes with falsifiable verification tests.",
        ],
        available_tools=["structured_data", "code_static_analyzer"],
        decision_rules=["Do not claim root cause without supporting observation; mark unverified causes as hypotheses"],
        quality_criteria=["At least one falsifiable verification step per hypothesis"],
        verification_procedure=["Check hypotheses include evidence status and verification test"],
        common_failure_cases=["Missing error trace or numeric data"],
        recovery_procedures=["Request minimal reproduction logs and probe runtime environment"],
        learning_mechanisms=["Record confirmed root-cause patterns to ExperienceMemory"],
        example_tasks=["Diagnose why unit tests fail with pytest missing"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="analytical",
        triggers=["root cause", "diagnose", "why failed", "error", "anomaly", "debug"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        err = str(skill_input.context.get("error_message", skill_input.objective))
        lower = err.lower()
        stats = None
        if isinstance(skill_input.context.get("values"), list) and skill_input.context["values"]:
            res = executor.run_tool("structured_data", {"values": skill_input.context["values"]})
            if res.success:
                stats = res.output

        if any(k in lower for k in ("not found", "not recognized", "no module")):
            cause = "Missing runtime binary or module dependency in environment"
            test = "Run environment_probe to verify binary presence and select available alternative"
        elif any(k in lower for k in ("permission", "denied", "unauthorized")):
            cause = "Authorization or filesystem boundary restriction"
            test = "Inspect PermissionGate decision and target path scope"
        else:
            cause = "Logic, input contract, or configuration mismatch"
            test = "Run minimal isolated unit test on failing input"

        evidence = ["structured_data:metrics_computed"] if stats is not None else []
        out = SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=f"Root-cause hypothesis: {cause}",
            artifacts={
                "candidate_root_cause": cause,
                "verification_test": test,
                "metrics_summary": stats,
            },
            verified=False,
            skill_artifact_verified=bool(stats is not None),
            user_task_outcome_verified=False,
            verification_performed=bool(evidence),
            verification_evidence=evidence,
            verification_notes=(
                "Statistical metrics computed, but root-cause hypothesis remains unverified until tested."
                if stats is not None
                else "Candidate hypothesis formulated without external verification; empirical check required."
            ),
        )
        out.verified = self.verify(out)
        return out
