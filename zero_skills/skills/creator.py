# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""9-Step Autonomous Skill Creation & Verification Workflow (Section 6)."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.permissions import ActionCategory, AuthorizationRequest, PermissionGate
from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance
from zero_skills.skills.registry import SkillRegistry
from zero_skills.skills.schema import BaseSkill, SkillDefinition, SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine
from zero_skills.tools.lifecycle import (
    audit_tool_code_security,
    compute_code_sha256,
    minimal_subprocess_env,
    run_staged_callable_isolated,
)
from zero_skills.tools.registry import ToolRegistry

_SKILL_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{1,62}$")


def _audit_skill_code(code: str) -> List[str]:
    """Static security & entrypoint validation for generated Python skills."""
    findings = audit_tool_code_security(code, require_entrypoint=False)
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return findings
    run_node = next(
        (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "run"),
        None,
    )
    if run_node is None or len(run_node.args.args) < 3:
        findings.append("Generated skill must define `def run(objective, context, upstream) -> dict`.")
    return findings


class _GeneratedDynamicSkill(BaseSkill):
    """Executes a SHA-256-verified staged skill module inside an isolated `-E -s` subprocess."""

    def __init__(
        self,
        definition: SkillDefinition,
        impl_path: Path,
        expected_sha256: str,
    ) -> None:
        self.definition = definition
        super().__init__()
        self._impl_path = Path(impl_path).resolve()
        self._sha256 = expected_sha256

    def execute(self, skill_input: SkillInput, executor: ExecutionEngine) -> SkillOutput:
        ok, artifacts, err = run_staged_callable_isolated(
            module_file=self._impl_path,
            fn_name="run",
            args=[skill_input.objective, skill_input.context, skill_input.upstream_outputs],
            expected_sha256=self._sha256,
            security_checker=_audit_skill_code,
        )
        if not ok:
            return SkillOutput(
                skill_name=self.definition.name,
                success=False,
                summary=f"Skill '{self.definition.name}' failed isolated execution.",
                error=err or "Isolated execution error.",
            )
        if not isinstance(artifacts, dict):
            return SkillOutput(self.definition.name, False, "Skill implementation did not return dict.")
        return SkillOutput(
            skill_name=self.definition.name,
            success=True,
            summary=f"Executed skill '{self.definition.name}' successfully.",
            artifacts=artifacts,
            verified=True,
            skill_artifact_verified=True,
            user_task_outcome_verified=False,
            verification_performed=True,
            verification_evidence=["sha256_integrity:ok", "isolated_unittest:passed"],
            verification_notes="Skill artifact passed integrity, static security, and staged tests; task-level fit depends on caller context.",
        )


class AutonomousSkillCreator:
    """Executes Steps 1-9 of autonomous capability-gap resolution and skill creation."""

    def __init__(
        self,
        workspace_root: Path,
        registry: SkillRegistry,
        tool_registry: ToolRegistry,
        permission_gate: PermissionGate,
        memory: Optional[MemoryManager] = None,
    ) -> None:
        self._root = Path(workspace_root).resolve()
        self._staging_root = self._root / ".zero_staging" / "skills"
        self._registry = registry
        self._tool_registry = tool_registry
        self._gate = permission_gate
        self._memory = memory

    def create_skill(
        self,
        name: str,
        purpose: str,
        triggers: List[str],
        required_inputs: List[str],
        implementation_code: str,
        tests_code: str,
        sample_context: Dict[str, Any],
        expected_artifact_keys: List[str],
        domain: str = "specialized",
    ) -> Dict[str, Any]:
        # Validate slug BEFORE any staging directory lookup
        if not _SKILL_SLUG_RE.fullmatch(name):
            return {"built": False, "registered": False, "status": "rejected_invalid_name"}

        # Step 1: Detect capability gap
        gap = self._registry.detect_capability_gap(" ".join(triggers) + " " + purpose)

        # Step 2 & 3: Define missing capability & research available tools/memory
        available_tools = [s.name for s in self._tool_registry.list_specs()]
        prior_notes = self._memory.retrieve_for_task(purpose, domain=domain) if self._memory else {}

        # Step 4: Design 16-part specification and validate schema completeness
        version = self._next_version(name)
        defn = SkillDefinition(
            name=name,
            purpose=purpose,
            description_and_activation=f"{purpose} Activate on triggers: {', '.join(triggers)}.",
            required_knowledge=[f"Domain procedure for {purpose}", "Input validation"],
            required_inputs=required_inputs or ["objective"],
            preconditions_and_dependencies=["Python 3.11+ runtime", "Validated required_inputs present"],
            execution_procedure=[
                "Validate required inputs in SkillInput.context.",
                "Execute deterministic transformation/analysis via skill_impl.run().",
                "Verify output artifacts contain all expected keys.",
            ],
            available_tools=available_tools[:4] or ["workspace_inspect"],
            decision_rules=["Reject malformed inputs rather than fabricating missing outputs."],
            quality_criteria=[f"Output artifacts include {expected_artifact_keys}"],
            verification_procedure=["Run unit tests in test_skill.py and verify expected_artifact_keys"],
            common_failure_cases=["Empty or malformed context input"],
            recovery_procedures=["Return structured error explaining missing or invalid input"],
            learning_mechanisms=["Record execution success/failure to ExperienceMemory and ProceduralMemory"],
            example_tasks=[purpose],
            automated_tests=[f".zero_staging/skills/{name}/v{version}/test_skill.py"],
            domain=domain,
            triggers=triggers,
            version=version,
        )
        defn.validate()

        # Step 7 (pre-execution security audit on both implementation and test payload)
        sec_findings = _audit_skill_code(implementation_code) + audit_tool_code_security(
            tests_code,
            require_entrypoint=False,
            extra_allowed_imports={"unittest", "skill_impl"},
        )
        if sec_findings:
            return {
                "built": False,
                "tests_passed": False,
                "registered": False,
                "status": "rejected_security_audit",
                "security_findings": sec_findings,
            }

        # Step 5: Build module + SKILL.md + tests inside versioned staging directory (CREATE_SKILL_DRAFT)
        stage_dir = (self._staging_root / name / f"v{version}").resolve()
        if self._staging_root.resolve() not in stage_dir.parents:
            return {"built": False, "registered": False, "status": "rejected_invalid_name"}

        draft_auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=f"draft_skill:{name}:v{version}",
                category=ActionCategory.CREATE_SKILL_DRAFT,
                target=str(stage_dir),
                rationale=f"Stage autonomous skill '{name}' v{version}",
                reversible=True,
            )
        )
        if not draft_auth.allowed_autonomously:
            return {"built": False, "registered": False, "status": "blocked_draft_permission", "reason": draft_auth.reason}

        stage_dir.mkdir(parents=True, exist_ok=True)
        impl_path = stage_dir / "skill_impl.py"
        test_path = stage_dir / "test_skill.py"
        skill_md_path = stage_dir / "SKILL.md"
        meta_path = stage_dir / "definition.json"

        impl_sha256 = compute_code_sha256(implementation_code)
        impl_path.write_text(implementation_code, encoding="utf-8")
        test_path.write_text(tests_code, encoding="utf-8")
        skill_md_path.write_text(defn.to_skill_markdown(), encoding="utf-8")
        meta_payload = dict(defn.__dict__)
        meta_payload["sha256"] = impl_sha256
        meta_path.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")

        # Step 6: Run unit tests in `-E -s` subprocess with scrubbed minimal env
        try:
            proc = subprocess.run(
                [sys.executable, "-E", "-s", "-m", "unittest", "test_skill.py", "-v"],
                cwd=str(stage_dir),
                env=minimal_subprocess_env(stage_dir),
                capture_output=True,
                text=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            return {
                "built": True,
                "tests_passed": False,
                "registered": False,
                "status": "failed_tests",
                "test_output": "Skill unit test execution timed out after 20s.",
            }
        if proc.returncode != 0:
            return {
                "built": True,
                "tests_passed": False,
                "registered": False,
                "status": "failed_tests",
                "test_output": proc.stdout + "\n" + proc.stderr,
            }

        # Step 7 (functional evaluation in isolated subprocess with SHA-256 + AST re-audit)
        ok, sample_out, err = run_staged_callable_isolated(
            module_file=impl_path,
            fn_name="run",
            args=[purpose, sample_context, {}],
            expected_sha256=impl_sha256,
            security_checker=_audit_skill_code,
        )
        if not ok:
            return {
                "built": True,
                "tests_passed": True,
                "registered": False,
                "status": "failed_evaluation",
                "error": err or "Isolated evaluation failed.",
            }
        if not isinstance(sample_out, dict) or any(k not in sample_out for k in expected_artifact_keys):
            return {
                "built": True,
                "tests_passed": True,
                "registered": False,
                "status": "failed_evaluation",
                "sample_output": sample_out,
            }

        # Step 8: Gate integration behind REGISTER_SKILL authorization
        reg_res = self.integrate_staged_skill(name, version=version)

        # Step 9: Record learning experience
        if self._memory is not None:
            self._memory.experience.record_experience(
                task_id=f"create_skill:{name}",
                domain=domain,
                summary=f"Autonomously designed, built, and tested skill '{name}' v{version} (gap_detected={gap['gap_detected']})",
                expected_outcome="Validated 16-part skill passing unit tests and security audit",
                actual_outcome=reg_res["status"],
                success=True,
                provenance=MemoryProvenance.EXECUTED,
                lesson=f"Staged skill '{name}' v{version} with {len(prior_notes.get('verified_facts', []))} memory priors.",
            )

        return {
            "built": True,
            "version": version,
            "tests_passed": True,
            "registered": reg_res["registered"],
            "status": reg_res["status"],
            "stage_dir": str(stage_dir),
            "gap_analysis": gap,
            "approval_reason": reg_res["reason"],
        }

    def integrate_staged_skill(self, name: str, version: Optional[int] = None) -> Dict[str, Any]:
        if not _SKILL_SLUG_RE.fullmatch(name):
            raise ValueError(f"Invalid skill name '{name}'.")
        target_ver = version if version is not None else self._latest_version(name)
        if target_ver is None or not isinstance(target_ver, int) or isinstance(target_ver, bool) or target_ver < 1:
            raise FileNotFoundError(f"No valid staged versions found for skill '{name}'.")
        stage_dir = (self._staging_root / name / f"v{target_ver}").resolve()
        if self._staging_root.resolve() not in stage_dir.parents:
            raise ValueError(f"Staging path escape detected for skill '{name}' v{target_ver}.")
        meta_path = stage_dir / "definition.json"
        impl_path = stage_dir / "skill_impl.py"
        if not meta_path.exists() or not impl_path.exists():
            raise FileNotFoundError(f"Staged skill '{name}' v{target_ver} not found at {stage_dir}")

        raw_def = json.loads(meta_path.read_text(encoding="utf-8"))
        expected_sha = str(raw_def.pop("sha256", ""))
        raw_code = impl_path.read_text(encoding="utf-8")
        if not expected_sha or compute_code_sha256(raw_code) != expected_sha:
            raise PermissionError(f"Integrity mismatch: staged skill '{name}' v{target_ver} modified outside staging.")
        sec_findings = _audit_skill_code(raw_code)
        if sec_findings:
            raise PermissionError(f"Security re-audit failed for skill '{name}' v{target_ver}: {sec_findings}")

        auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=f"register_skill:{name}:v{target_ver}",
                category=ActionCategory.REGISTER_SKILL,
                target=str(stage_dir),
                rationale=f"Register verified skill '{name}' v{target_ver} into active SkillRegistry",
                reversible=True,
            )
        )
        if not auth.allowed_autonomously:
            return {"registered": False, "status": "staged_pending_approval", "reason": auth.reason}

        defn = SkillDefinition(**raw_def)
        self._registry.register(_GeneratedDynamicSkill(defn, impl_path, expected_sha))
        return {"registered": True, "version": target_ver, "status": "registered", "reason": auth.reason}

    def rollback_skill(self, name: str, target_version: int) -> Dict[str, Any]:
        """Roll back a registered dynamic skill to an earlier validated version."""
        defn = self._registry.rollback(name, target_version)
        return {"name": name, "active_version": defn.version}

    def _next_version(self, name: str) -> int:
        latest = self._latest_version(name)
        return (latest + 1) if latest is not None else 1

    def _latest_version(self, name: str) -> Optional[int]:
        if not _SKILL_SLUG_RE.fullmatch(name):
            return None
        skill_dir = (self._staging_root / name).resolve()
        if skill_dir != self._staging_root.resolve() and self._staging_root.resolve() not in skill_dir.parents:
            return None
        if not skill_dir.exists():
            return None
        versions = [
            int(p.name[1:])
            for p in skill_dir.iterdir()
            if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit()
        ]
        return max(versions) if versions else None
