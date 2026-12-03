# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Operational modular skills: task planning & environment diagnostics."""

from __future__ import annotations

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class TaskPlanningSkill(BaseSkill):
    """Builds dependency-ordered execution plans with permission and rollback checkpoints."""

    definition = SkillDefinition(
        name="task-planning-and-orchestration",
        purpose="Plan multi-step workflows with resource checks, permission gates, and verification steps.",
        description_and_activation=(
            "Operational planning skill. Activate when coordinating multi-stage work or selecting skill sequences."
        ),
        required_knowledge=["Task sequencing", "Permission boundaries", "Verification gates"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["Objective is provided"],
        execution_procedure=[
            "Identify target deliverables and permission sensitivity.",
            "Map sequential skill chain and required tools.",
            "Attach verification and rollback checkpoints per stage.",
        ],
        available_tools=["workspace_inspect", "environment_probe"],
        decision_rules=["Gate destructive or external stages behind explicit approval checkpoints"],
        quality_criteria=["Each step names inputs, outputs, and verification method"],
        verification_procedure=["Check plan steps cover execution and verification"],
        common_failure_cases=["Unordered flat checklist missing dependencies"],
        recovery_procedures=["Insert environment diagnostic step before execution"],
        learning_mechanisms=["Update procedural memory stats based on plan completion rate"],
        example_tasks=["Plan implementation and testing of a new module"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="operational",
        triggers=["plan", "orchestrate", "schedule", "organize", "workflow", "roadmap"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        plan = [
            {"stage": 1, "name": "Inspect & Clarify", "verification": "Inputs and constraints documented"},
            {"stage": 2, "name": "Design & Safety Gate", "verification": "Permission boundaries checked"},
            {"stage": 3, "name": "Execute Modular Steps", "verification": "Intermediate outputs verified"},
            {"stage": 4, "name": "Reflect & Record", "verification": "Verified outcome persisted"},
        ]
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=f"Created {len(plan)}-stage operational execution plan.",
            artifacts={"plan": plan, "objective": skill_input.objective},
            verified=False,
            skill_artifact_verified=False,
            user_task_outcome_verified=False,
            verification_performed=False,
            verification_evidence=[],
            verification_notes="Operational execution plan structured; stage execution and verification not yet run.",
        )


class EnvironmentDiagnosticsSkill(BaseSkill):
    """Probes runtime OS, Python tooling, and workspace file state."""

    definition = SkillDefinition(
        name="environment-diagnostics",
        purpose="Inspect real digital workspace and installed runtime capabilities before acting.",
        description_and_activation=(
            "Digital environment diagnostic skill. Activate before running tests, builds, or troubleshooting setup."
        ),
        required_knowledge=["OS paths", "Python stdlib tooling", "Capability probing"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["environment_probe and workspace_inspect tools registered"],
        execution_procedure=[
            "Run environment_probe to detect available tools (python, git, node, pytest).",
            "Run workspace_inspect to list files inside workspace.",
            "Return verified environment inventory.",
        ],
        available_tools=["environment_probe", "workspace_inspect"],
        decision_rules=["Never assume a tool like pytest is installed without probing"],
        quality_criteria=["Observed binaries and file list attached"],
        verification_procedure=["Both probe outputs report verified=True"],
        common_failure_cases=["Missing binaries or unreadable workspace path"],
        recovery_procedures=["Fallback to Python stdlib tools when external binaries are absent"],
        learning_mechanisms=["Cache verified environment facts into SemanticMemory"],
        example_tasks=["Check why pytest failed and find working test runner"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="operational",
        triggers=["environment", "diagnose setup", "installed", "pytest", "workspace", "probe"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        probe = executor.run_tool("environment_probe", {})
        files = executor.run_tool("workspace_inspect", {"action": "list"})
        if not probe.success:
            return SkillOutput(self.definition.name, False, "Environment probe failed.", error=probe.error)
        evidence = ["environment_probe:verified"] + (["workspace_inspect:verified"] if files.success else [])
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary="Probed digital environment and workspace files.",
            artifacts={
                "environment": probe.output,
                "workspace_files": files.output.get("files", []) if files.success else [],
            },
            verified=True,
            skill_artifact_verified=True,
            user_task_outcome_verified=False,
            verification_performed=True,
            verification_evidence=evidence,
            verification_notes="Environment and workspace inventory verified via runtime probe tools.",
        )
