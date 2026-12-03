# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Technical modular skills: code synthesis + AST QA, and debugging/test verification."""

from __future__ import annotations

from typing import Any, Dict

from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class CodeSynthesisAndQASkill(BaseSkill):
    """Generates clean modular Python/UI scaffolding and verifies it via AST static analysis."""

    definition = SkillDefinition(
        name="code-synthesis-and-qa",
        purpose="Synthesize modular code artifacts from specs and validate syntax/structure with AST QA.",
        description_and_activation=(
            "Software synthesis & QA skill. Activate when building modules, dashboards, prototypes, or utilities."
        ),
        required_knowledge=["Modular Python design", "AST syntax validation", "Separation of concerns"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["code_static_analyzer tool registered"],
        execution_procedure=[
            "Read upstream design/decomposition artifacts if present.",
            "Synthesize clean, documented Python module implementing the specified data model/render logic.",
            "Validate generated source with code_static_analyzer tool.",
            "Optionally persist artifact inside workspace via artifact_writer when output_path is specified.",
        ],
        available_tools=["code_static_analyzer", "artifact_writer", "test_runner"],
        decision_rules=["Never emit code without passing AST validation"],
        quality_criteria=["Zero syntax errors", "Functions/classes verified via AST inspection"],
        verification_procedure=["Confirm code_static_analyzer returns success=True and expected symbols"],
        common_failure_cases=["Generated code contains syntax errors or escapes workspace write bounds"],
        recovery_procedures=["Fix syntax issue and re-run AST verification before persisting"],
        learning_mechanisms=["Track AST pass rate and downstream test execution pass rate"],
        example_tasks=["Implement a dashboard data model and renderer module"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine::test_multi_skill_orchestration_chains_structured_outputs"],
        domain="technical",
        triggers=["implement", "code", "build", "program", "develop", "dashboard", "prototype", "script"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        ui_spec = skill_input.upstream_outputs.get("ui-ux-architecture-design", {})
        regions = ui_spec.get("layout_regions", [{"id": "main", "role": skill_input.objective}])
        components = ui_spec.get("components", ["PrimaryModule"])

        generated_code = (
            '"""Auto-synthesized verified prototype module."""\n\n'
            "from dataclasses import dataclass\n"
            "from typing import Dict\n\n\n"
            "@dataclass\n"
            "class ComponentSpec:\n"
            "    name: str\n"
            "    region_id: str\n\n\n"
            "def build_blueprint() -> Dict[str, object]:\n"
            '    """Return verified layout and component configuration."""\n'
            f"    regions = {repr(regions)}\n"
            f"    components = {repr(components)}\n"
            '    return {"regions": regions, "components": components, "status": "ready"}\n'
        )

        ast_res = executor.run_tool("code_static_analyzer", {"code": generated_code})
        if not ast_res.success:
            return SkillOutput(
                skill_name=self.definition.name,
                success=False,
                summary="Code synthesis failed AST static check.",
                error=ast_res.error,
            )

        written_path = None
        if skill_input.context.get("output_path"):
            write_res = executor.run_tool(
                "artifact_writer",
                {"relative_path": str(skill_input.context["output_path"]), "content": generated_code},
            )
            if not write_res.success:
                return SkillOutput(
                    skill_name=self.definition.name,
                    success=False,
                    summary="Failed writing synthesized artifact.",
                    error=write_res.error,
                )
            written_path = write_res.output.get("path")

        out = SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary="Synthesized modular Python implementation and passed AST verification.",
            artifacts={
                "code": generated_code,
                "ast_verified": True,
                "ast_symbols": ast_res.output,
                "written_path": written_path,
            },
            verified=True,
            skill_artifact_verified=True,
            user_task_outcome_verified=False,
            verification_performed=True,
            verification_evidence=["code_static_analyzer:ast_ok"],
            verification_notes="Synthesized code passed Python AST check; end-to-end runtime behavior requires task tests.",
        )
        out.verified = self.verify(out)
        return out


class DebuggingVerificationSkill(BaseSkill):
    """Diagnoses source syntax/tests and executes real test runner verification."""

    definition = SkillDefinition(
        name="debugging-and-verification",
        purpose="Inspect source code and run automated tests to verify behavior or isolate defects.",
        description_and_activation=(
            "Debugging and QA verification skill. Activate to inspect code defects or run unit test verification."
        ),
        required_knowledge=["AST fault isolation", "Python unittest execution"],
        required_inputs=["objective"],
        preconditions_and_dependencies=["code_static_analyzer or test_runner available"],
        execution_procedure=[
            "Inspect target code via code_static_analyzer if source code is provided.",
            "Execute unittest suite via test_runner when test_dir is provided.",
            "Report exact observed results without guessing.",
        ],
        available_tools=["code_static_analyzer", "test_runner", "workspace_inspect"],
        decision_rules=["Never report tests passing unless test_runner executed and returned exit code 0"],
        quality_criteria=["Exact AST or test_runner evidence included in artifacts"],
        verification_procedure=["Verify tool outputs carry verified=True"],
        common_failure_cases=["Missing test directory or syntax errors in source"],
        recovery_procedures=["Probe workspace structure first to locate valid test directories"],
        learning_mechanisms=["Log defect signatures to ExperienceMemory"],
        example_tasks=["Verify synthesized code and run tests"],
        automated_tests=["tests/test_skills.py::TestPracticalSkillEngine"],
        domain="technical",
        triggers=["debug", "verify", "test", "qa", "fix bug", "check code"],
    )

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        artifacts: Dict[str, Any] = {}
        code = skill_input.context.get("code") or skill_input.upstream_outputs.get(
            "code-synthesis-and-qa", {}
        ).get("code")
        if code:
            ast_res = executor.run_tool("code_static_analyzer", {"code": code})
            artifacts["ast_check"] = ast_res.output if ast_res.success else {"error": ast_res.error}
            if not ast_res.success:
                return SkillOutput(
                    self.definition.name,
                    False,
                    "AST verification detected syntax error.",
                    artifacts=artifacts,
                    error=ast_res.error,
                )

        if skill_input.context.get("test_dir"):
            test_res = executor.run_tool("test_runner", {"test_dir": str(skill_input.context["test_dir"])})
            artifacts["test_run"] = test_res.output
            if not test_res.success:
                return SkillOutput(
                    self.definition.name,
                    False,
                    "Test suite execution failed.",
                    artifacts=artifacts,
                    error=test_res.error,
                )

        if not artifacts:
            return SkillOutput(
                skill_name=self.definition.name,
                success=False,
                summary="Insufficient target: provide source 'code' or 'test_dir' to verify.",
                error="Missing verification target ('code' or 'test_dir').",
                verified=False,
            )

        evidence: List[str] = []
        if "ast_check" in artifacts:
            evidence.append("code_static_analyzer:ast_ok")
        if "test_run" in artifacts:
            evidence.append("test_runner:passed")
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary="Debugging and verification checks completed cleanly.",
            artifacts=artifacts,
            verified=True,
            skill_artifact_verified=True,
            user_task_outcome_verified=bool("test_run" in artifacts),
            verification_performed=True,
            verification_evidence=evidence,
            verification_notes=(
                "Source AST and automated test suite verified."
                if "test_run" in artifacts
                else "Source AST syntax verified; runtime test suite not executed."
            ),
        )
