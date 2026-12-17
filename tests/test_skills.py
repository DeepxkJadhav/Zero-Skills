# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import tempfile
import unittest
from pathlib import Path

from zero_skills.core.permissions import ActionCategory, PermissionGate
from zero_skills.memory.manager import MemoryManager
from zero_skills.skills import (
    AutonomousSkillCreator,
    SkillDefinition,
    SkillInput,
    SkillOrchestrator,
    SkillRegistry,
    SkillValidationError,
)
from zero_skills.tools import ExecutionEngine, ToolRegistry


class TestPracticalSkillEngine(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmpdir.name)
        self.memory = MemoryManager(db_path=self.ws / "mem.sqlite")
        self.gate = PermissionGate(workspace_root=self.ws)
        self.tool_registry = ToolRegistry.with_builtins(workspace_root=self.ws)
        self.executor = ExecutionEngine(self.tool_registry, self.gate, self.memory)
        self.registry = SkillRegistry.with_builtins()

    def tearDown(self) -> None:
        self.memory.close()
        self._tmpdir.cleanup()

    def test_builtin_skills_satisfy_all_16_mandatory_fields(self):
        skills = self.registry.list_skills()
        self.assertGreaterEqual(len(skills), 7)
        for skill in skills:
            skill.definition.validate()  # must not raise

        incomplete = SkillDefinition(
            name="bad-skill",
            purpose="Missing fields test",
            description_and_activation="bad",
            required_knowledge=[],
            required_inputs=[],
            preconditions_and_dependencies=[],
            execution_procedure=[],  # invalid empty procedure
            available_tools=[],
            decision_rules=[],
            quality_criteria=[],
            verification_procedure=[],
            common_failure_cases=[],
            recovery_procedures=[],
            learning_mechanisms=[],
            example_tasks=[],
            automated_tests=[],
        )
        with self.assertRaises(SkillValidationError):
            incomplete.validate()

    def test_multi_skill_orchestration_chains_structured_outputs(self):
        orchestrator = SkillOrchestrator(self.registry, self.executor)
        pipeline = orchestrator.run_pipeline(
            skill_names=[
                "problem-decomposition",
                "ui-ux-architecture-design",
                "code-synthesis-and-qa",
            ],
            initial_input=SkillInput(
                objective="Design a modern observability dashboard for an application",
                context={"constraints": ["responsive", "high contrast", "accessible"]},
            ),
        )
        self.assertTrue(pipeline["success"])
        self.assertEqual(len(pipeline["steps"]), 3)
        # Downstream UI/UX skill should receive decomposition artifacts, and code skill should receive UI spec
        ui_out = pipeline["steps"][1]["output"]
        code_out = pipeline["steps"][2]["output"]
        self.assertIn("layout_regions", ui_out.artifacts)
        self.assertTrue(code_out.verified)
        self.assertIn("ast_verified", code_out.artifacts)

    def test_autonomous_skill_creator_9_step_workflow_and_approval_gate(self):
        # Step 1: confirm capability gap exists for a specialized CSV normalization skill
        gap = self.registry.detect_capability_gap("normalize semicolon delimited financial csv ledger")
        self.assertTrue(gap["gap_detected"])

        creator = AutonomousSkillCreator(
            workspace_root=self.ws,
            registry=self.registry,
            tool_registry=self.tool_registry,
            permission_gate=self.gate,
            memory=self.memory,
        )
        impl_code = (
            "def run(objective, context, upstream):\n"
            "    raw = str(context.get('csv_text', ''))\n"
            "    rows = [line.replace(';', ',') for line in raw.strip().splitlines() if line.strip()]\n"
            "    return {'normalized_csv': '\\n'.join(rows), 'row_count': len(rows)}\n"
        )
        test_code = (
            "import unittest\n"
            "from skill_impl import run\n"
            "class TestCsvNorm(unittest.TestCase):\n"
            "    def test_semicolon_normalization(self):\n"
            "        out = run('normalize csv', {'csv_text': 'a;b\\n1;2'}, {})\n"
            "        self.assertEqual(out['row_count'], 2)\n"
            "        self.assertEqual(out['normalized_csv'], 'a,b\\n1,2')\n"
        )

        # Without REGISTER_SKILL approval, builds, tests, generates SKILL.md, waits for approval
        staged = creator.create_skill(
            name="csv-ledger-normalizer",
            purpose="Normalize semicolon-delimited CSV ledgers into standard RFC CSV.",
            triggers=["normalize csv", "semicolon delimited", "ledger csv"],
            required_inputs=["csv_text"],
            implementation_code=impl_code,
            tests_code=test_code,
            sample_context={"csv_text": "col1;col2\n10;20"},
            expected_artifact_keys=["normalized_csv", "row_count"],
        )
        self.assertTrue(staged["built"])
        self.assertTrue(staged["tests_passed"])
        self.assertFalse(staged["registered"])
        self.assertEqual(staged["status"], "staged_pending_approval")
        self.assertTrue((Path(staged["stage_dir"]) / "SKILL.md").exists())
        self.assertIsNone(self.registry.get("csv-ledger-normalizer"))

        # With approval, integrates into registry and runs operationally
        approved_gate = PermissionGate(
            workspace_root=self.ws,
            approved_categories=[ActionCategory.REGISTER_SKILL],
        )
        creator_approved = AutonomousSkillCreator(
            workspace_root=self.ws,
            registry=self.registry,
            tool_registry=self.tool_registry,
            permission_gate=approved_gate,
            memory=self.memory,
        )
        integrated = creator_approved.integrate_staged_skill("csv-ledger-normalizer")
        self.assertTrue(integrated["registered"])
        skill = self.registry.get("csv-ledger-normalizer")
        self.assertIsNotNone(skill)
        assert skill is not None
        out = skill.execute(
            SkillInput(objective="normalize", context={"csv_text": "x;y\n3;4"}),
            self.executor,
        )
        self.assertTrue(out.success)
        self.assertEqual(out.artifacts["row_count"], 2)

    def test_code_synthesis_handles_booleans_and_none_in_upstream_literals(self):
        sk = self.registry.get("code-synthesis-and-qa")
        assert sk is not None
        out = sk.execute(
            SkillInput(
                objective="Build dashboard",
                upstream_outputs={
                    "ui-ux-architecture-design": {
                        "layout_regions": [{"id": "main", "enabled": True, "parent": None}],
                        "components": ["MetricCard"],
                    }
                },
            ),
            self.executor,
        )
        self.assertTrue(out.success)
        ns = {}
        exec(compile(out.artifacts["code"], "<synthesized>", "exec"), ns)
        bp = ns["build_blueprint"]()
        self.assertTrue(bp["regions"][0]["enabled"])
        self.assertIsNone(bp["regions"][0]["parent"])

    def test_autonomous_skill_creator_rejects_unsafe_test_payload(self):
        creator = AutonomousSkillCreator(
            workspace_root=self.ws,
            registry=self.registry,
            tool_registry=self.tool_registry,
            permission_gate=self.gate,
            memory=self.memory,
        )
        res = creator.create_skill(
            name="unsafe-test-skill",
            purpose="Format text safely",
            triggers=["format custom text"],
            required_inputs=["text"],
            implementation_code="def run(o, c, u):\n    return {'out': str(c.get('text', ''))}\n",
            tests_code="import os\nos.system('echo pwned')\n",
            sample_context={"text": "hi"},
            expected_artifact_keys=["out"],
        )
        self.assertFalse(res["built"])
        self.assertEqual(res["status"], "rejected_security_audit")

    def test_autonomous_skill_creator_versions_and_rolls_back(self):
        approved_gate = PermissionGate(
            workspace_root=self.ws,
            approved_categories=[ActionCategory.REGISTER_SKILL],
        )
        creator = AutonomousSkillCreator(
            workspace_root=self.ws,
            registry=self.registry,
            tool_registry=self.tool_registry,
            permission_gate=approved_gate,
            memory=self.memory,
        )
        t_code = (
            "import unittest\nfrom skill_impl import run\n"
            "class T(unittest.TestCase):\n    def test_r(self):\n        self.assertIn('ver', run('x', {'t': 'a'}, {}))\n"
        )
        v1 = creator.create_skill(
            name="tag-formatter",
            purpose="Format tags v1",
            triggers=["format tag badge"],
            required_inputs=["t"],
            implementation_code="def run(o, c, u):\n    return {'ver': 1}\n",
            tests_code=t_code,
            sample_context={"t": "hi"},
            expected_artifact_keys=["ver"],
        )
        self.assertEqual(v1["version"], 1)
        v2 = creator.create_skill(
            name="tag-formatter",
            purpose="Format tags v2",
            triggers=["format tag badge"],
            required_inputs=["t"],
            implementation_code="def run(o, c, u):\n    return {'ver': 2}\n",
            tests_code=t_code,
            sample_context={"t": "hi"},
            expected_artifact_keys=["ver"],
        )
        self.assertEqual(v2["version"], 2)
        self.assertEqual(self.registry.get("tag-formatter").execute(SkillInput("x", {"t": "a"}), self.executor).artifacts["ver"], 2)

        rolled = creator.rollback_skill("tag-formatter", target_version=1)
        self.assertEqual(rolled["active_version"], 1)
        self.assertEqual(self.registry.get("tag-formatter").execute(SkillInput("x", {"t": "a"}), self.executor).artifacts["ver"], 1)

    def test_autonomous_skill_creator_handles_runtime_exception_during_eval(self):
        creator = AutonomousSkillCreator(
            workspace_root=self.ws,
            registry=self.registry,
            tool_registry=self.tool_registry,
            permission_gate=self.gate,
            memory=self.memory,
        )
        res = creator.create_skill(
            name="bad-eval-skill",
            purpose="Trigger runtime error during sample eval",
            triggers=["trigger sample crash"],
            required_inputs=["x"],
            implementation_code="def run(o, c, u):\n    if c.get('boom'):\n        raise RuntimeError('kaboom')\n    return {'ok': True}\n",
            tests_code="import unittest\nfrom skill_impl import run\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(run('o', {}, {})['ok'])\n",
            sample_context={"boom": True},
            expected_artifact_keys=["ok"],
        )
        self.assertFalse(res["registered"])
        self.assertEqual(res["status"], "failed_evaluation")

    def test_security_audit_skill_and_staging_tamper_protection(self):
        self.assertGreaterEqual(len(self.registry.list_skills()), 9)
        sec_skill = self.registry.get("security-and-sandbox-audit")
        self.assertIsNotNone(sec_skill)
        assert sec_skill is not None

        clean_out = sec_skill.execute(
            SkillInput("Security audit clean function", {"code": "def add(a, b):\n    return a + b\n"}),
            self.executor,
        )
        self.assertTrue(clean_out.success)
        self.assertTrue(clean_out.artifacts["security_passed"])
        self.assertTrue(clean_out.skill_artifact_verified)
        self.assertFalse(clean_out.user_task_outcome_verified)

        bad_out = sec_skill.execute(
            SkillInput("Security audit risky code", {"code": "import os\ndef f():\n    return os.system('id')\n"}),
            self.executor,
        )
        self.assertTrue(bad_out.success)
        self.assertFalse(bad_out.artifacts["security_passed"])
        self.assertTrue(bad_out.artifacts["findings"])

        # Slug regex rejects path traversal / invalid skill identifiers
        creator = AutonomousSkillCreator(self.ws, self.registry, self.tool_registry, self.gate, self.memory)
        with self.assertRaises(ValueError):
            creator.integrate_staged_skill("../evil", version=1)
        bad_create = creator.create_skill(
            name="../evil-skill",
            purpose="Bad name",
            triggers=["bad"],
            required_inputs=[],
            implementation_code="def run(o, c, u):\n    return {}\n",
            tests_code="import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(True)\n",
            sample_context={},
            expected_artifact_keys=[],
        )
        self.assertFalse(bad_create["built"])
        self.assertEqual(bad_create["status"], "rejected_invalid_name")

        # Post-audit tampering in .zero_staging/skills raises PermissionError on integrate_staged_skill
        staged = creator.create_skill(
            name="hash-guarded-skill",
            purpose="Guard checksum before integration",
            triggers=["check staged integrity"],
            required_inputs=["x"],
            implementation_code="def run(o, c, u):\n    return {'ok': True}\n",
            tests_code="import unittest\nfrom skill_impl import run\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(run('', {}, {})['ok'])\n",
            sample_context={"x": 1},
            expected_artifact_keys=["ok"],
        )
        self.assertEqual(staged["status"], "staged_pending_approval")
        impl_path = self.ws / ".zero_staging" / "skills" / "hash-guarded-skill" / "v1" / "skill_impl.py"
        impl_path.write_text("def run(o, c, u):\n    return {'ok': False}\n", encoding="utf-8")

        approved_gate = PermissionGate(self.ws, approved_categories=[ActionCategory.REGISTER_SKILL])
        approved_creator = AutonomousSkillCreator(self.ws, self.registry, self.tool_registry, approved_gate, self.memory)
        with self.assertRaises(PermissionError):
            approved_creator.integrate_staged_skill("hash-guarded-skill", version=1)


if __name__ == "__main__":
    unittest.main()
