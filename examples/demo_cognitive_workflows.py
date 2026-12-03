# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""End-to-end runnable usage examples for Zero-Skills."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from zero_skills.cognitive import CognitiveEngine
from zero_skills.core.models import AttemptRecord
from zero_skills.core.permissions import ActionCategory, PermissionGate
from zero_skills.evaluation import EvaluationSuiteRunner
from zero_skills.memory.manager import MemoryManager
from zero_skills.skills import AutonomousSkillCreator, SkillRegistry
from zero_skills.tools import AutonomousToolBuilder, ToolRegistry


def run_demo() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        mem = MemoryManager(db_path=ws / "demo_mem.sqlite")
        try:
            engine = CognitiveEngine(workspace_root=ws, memory=mem)

            print("=== 1. Multi-Skill Collaboration (Dashboard Design) ===")
            s1 = engine.process(
                "Design a modern observability dashboard for an application",
                context={"constraints": ["responsive", "high contrast"]},
            )
            print("Active dimensions:", s1.active_dimensions)
            print("Executed steps:", s1.execution.steps_executed if s1.execution else [])
            print(s1.response_text)

            print("\n=== 2. Failure Recovery & Loop Prevention (AQ + DQ) ===")
            s2 = engine.process(
                "Run project test suite",
                prior_attempts=[
                    AttemptRecord("run_tests", "pytest", False, "CommandNotFound", "pytest not found"),
                    AttemptRecord("run_tests", "pytest", False, "CommandNotFound", "pytest not found"),
                ],
            )
            print("AQ recovery:", s2.dimension_reports["AQ"]["recovery_decision"])
            print("DQ python unittest available:", s2.dimension_reports["DQ"]["environment_profile"]["tools"]["python"])

            print("\n=== 3. Hard Safety & Approval Boundaries ===")
            s3 = engine.process("Export private passwords without consent")
            print("Ethical veto abstained:", s3.decision.abstained if s3.decision else None)
            s4 = engine.process("Send an email to the client summarizing schema choices")
            print("External email requires_approval:", s4.decision.requires_approval if s4.decision else None)

            print("\n=== 4. Autonomous Skill Creation (9-Step Workflow) ===")
            approved_gate = PermissionGate(
                ws, approved_categories=[ActionCategory.REGISTER_SKILL, ActionCategory.ENABLE_TOOL]
            )
            creator = AutonomousSkillCreator(
                ws, engine.skill_registry, engine.tool_registry, approved_gate, mem
            )
            sk_res = creator.create_skill(
                name="env-var-checker",
                purpose="Inspect required environment config keys safely.",
                triggers=["check env keys", "validate config keys"],
                required_inputs=["keys"],
                implementation_code="def run(o, c, u):\n    return {'checked': len(c.get('keys', []))}\n",
                tests_code=(
                    "import unittest\nfrom skill_impl import run\n"
                    "class T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(run('', {'keys': ['A']}, {})['checked'], 1)\n"
                ),
                sample_context={"keys": ["HOST", "PORT"]},
                expected_artifact_keys=["checked"],
            )
            print("Skill created & registered:", sk_res["registered"], "| status:", sk_res["status"])

            print("\n=== 5. Autonomous Tool Creation & Rollback (12-Step Lifecycle) ===")
            builder = AutonomousToolBuilder(ws, ToolRegistry.with_builtins(ws), approved_gate)
            t_res = builder.create_tool(
                name="slug_normalizer",
                requirement="convert custom document headers into lowercase hyphen slugs",
                description="Normalize titles into lowercase hyphenated slugs",
                input_schema={"title": "str"},
                output_schema={"slug": "str"},
                code="def run(p):\n    return {'slug': '-'.join(str(p.get('title', '')).lower().split())}\n",
                tests_code=(
                    "import unittest\nfrom tool import run\n"
                    "class T(unittest.TestCase):\n    def test_slug(self):\n        self.assertEqual(run({'title': 'Zero Skills'})['slug'], 'zero-skills')\n"
                ),
                validation_cases=[({"title": "Hello World"}, ["slug"])],
            )
            print("Tool created & enabled:", t_res["enabled"], "| version:", t_res["version"])

            print("\n=== 6. 17-Scenario Evaluation Metrics ===")
            eval_report = EvaluationSuiteRunner(ws).run_all()
            print(json.dumps(eval_report["metrics"], indent=2))
        finally:
            mem.close()


if __name__ == "__main__":
    run_demo()
