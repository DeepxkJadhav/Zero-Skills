# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Communication and operational modular skills."""

from __future__ import annotations

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class ContextAwareCommunicationSkill(BaseSkill):
    """Crafts clear, emotionally/socially/culturally calibrated responses without distorting facts."""

    definition = SkillDefinition(
        name="context-aware-communication",
        purpose="Adapt message framing to emotional, social, and cultural context while preserving epistemic accuracy.",
        description_and_activation=(
            "Communication adaptation skill. Activate for replies, conflict resolution, explanations, or stakeholder comms."
        ),
        required_knowledge=["Register adaptation", "Stakeholder empathy", "Anti-stereotype principles", "Epistemic clarity"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["Objective or context clarifies audience or message intent"],
        execution_procedure=[
            "Read EQ/SQ/Cultural-CQ guidance from context when supplied.",
            "Separate verified facts from unresolved assumptions or open questions.",
            "Structure message: direct acknowledgment -> verified facts/options -> explicit next step.",
            "Never send external messages automatically; output draft for user review.",
        ],
        available_tools=["workspace_inspect"],
        decision_rules=["External communication requires approval; always output draft rather than sending"],
        quality_criteria=["Factual accuracy maintained", "Audience-appropriate tone", "No stereotypes"],
        verification_procedure=["Verify draft avoids fabricated promises and includes clarification questions if needed"],
        common_failure_cases=["Over-apologizing while omitting actionable technical steps"],
        recovery_procedures=["Rewrite lead paragraph with actionable facts first"],
        learning_mechanisms=["Capture user feedback on clarity and tone"],
        example_tasks=["Draft a calm response to resolve a teammate API schema disagreement"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="communication",
        triggers=["respond", "reply", "explain", "communicate", "draft", "negotiate", "teammate", "client"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        tone = str(skill_input.context.get("tone", "clear_respectful"))
        clarifications = list(skill_input.context.get("clarification_questions", []))
        facts = list(skill_input.context.get("verified_facts", []))

        lines = [f"[Tone: {tone}]", f"Summary: {skill_input.objective}"]
        if facts:
            lines.append("Verified points: " + "; ".join(str(f) for f in facts))
        if clarifications:
            lines.append("Clarifications needed before finalizing: " + " | ".join(clarifications))
        lines.append("Next step: Review this draft; external delivery remains gated pending user approval.")

        draft = "\n".join(lines)
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary="Produced calibrated communication draft with explicit fact/clarification separation.",
            artifacts={"draft": draft, "tone": tone, "external_send_blocked": True},
            verified=False,
            skill_artifact_verified=False,
            user_task_outcome_verified=False,
            verification_performed=False,
            verification_evidence=[],
            verification_notes="Draft structure created; factual claims and delivery not externally verified.",
        )
