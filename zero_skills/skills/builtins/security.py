# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Security and sandbox static auditing built-in practical skill."""

from __future__ import annotations

from typing import Any, Dict, List

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine
from zero_skills.tools.lifecycle import audit_tool_code_security


class SecurityAuditSkill(BaseSkill):
    """Performs AST sandbox, introspection-escape, and hardcoded-secret audits on Python code."""

    definition = SkillDefinition(
        name="security-and-sandbox-audit",
        purpose="Audit Python code or staged extensions for sandbox escapes, dunder/frame traversal, and hardcoded secrets.",
        description_and_activation=(
            "Security and sandbox audit skill. Activate strictly when auditing Python snippets or extensions for vulnerabilities."
        ),
        required_knowledge=["AST security inspection", "Python sandbox boundaries", "Secret pattern detection"],
        required_inputs=["objective", "code"],
        preconditions_and_dependencies=["Python code string provided in context['code']"],
        execution_procedure=[
            "Run audit_tool_code_security on provided Python source.",
            "Inspect structural AST via code_static_analyzer when syntactically valid.",
            "Report exact findings separately from verified safe status.",
        ],
        available_tools=["code_static_analyzer"],
        decision_rules=["Never declare code safe if any security or syntax finding exists."],
        quality_criteria=["All sandbox escape and secret findings surfaced explicitly."],
        verification_procedure=["Confirm static audit ran over full parsed AST cleanly."],
        common_failure_cases=["Missing 'code' payload or malformed Python syntax"],
        recovery_procedures=["Surface exact SyntaxError line details or request code input"],
        learning_mechanisms=["Track detected escape signatures for regression coverage"],
        example_tasks=["Security audit a Python plugin for credential exposure or sandbox escapes"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="technical",
        triggers=["security audit", "sandbox audit", "vulnerability scan", "secret scan"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        code = skill_input.context.get("code") or skill_input.upstream_outputs.get(
            "code-synthesis-and-qa", {}
        ).get("code")
        if not isinstance(code, str) or not code.strip():
            return SkillOutput(
                skill_name=self.definition.name,
                success=False,
                summary="Insufficient target: provide Python source in context['code'] to security-audit.",
                error="Missing 'code' payload for security audit.",
                verified=False,
            )

        findings: List[str] = audit_tool_code_security(code, require_entrypoint=False)
        ast_res = executor.run_tool("code_static_analyzer", {"code": code})
        passed = (len(findings) == 0) and ast_res.success
        artifacts: Dict[str, Any] = {
            "security_passed": passed,
            "findings": findings,
            "ast_check": ast_res.output if ast_res.success else {"error": ast_res.error},
        }
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=(
                "Security and AST audit passed with 0 findings."
                if passed
                else f"Security/AST audit flagged {len(findings) + (0 if ast_res.success else 1)} issue(s)."
            ),
            artifacts=artifacts,
            verified=True,
            skill_artifact_verified=True,
            user_task_outcome_verified=False,
            verification_performed=True,
            verification_evidence=["audit_tool_code_security:completed", "code_static_analyzer:completed"],
            verification_notes="Static security & AST audit executed on supplied Python code; dynamic runtime testing remains separate.",
        )
