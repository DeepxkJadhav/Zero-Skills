# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.cognitive import CognitiveEngine
from zero_skills.core.permissions import PermissionGate
from zero_skills.evaluation import DualModeComparator, DualModeConfig, analyze_comparison
from zero_skills.evaluation.routing_metrics import (
    RoutingVerificationCase,
    compute_routing_and_verification_metrics,
)
from zero_skills.memory.manager import MemoryManager
from zero_skills.skills import SkillInput, SkillOrchestrator, SkillRegistry
from zero_skills.tools import ToolRegistry


class _EchoStubRuntime:
    """Deterministic stub completion transport for testing evaluator routing checks and repetition."""

    def __init__(self) -> None:
        self.calls: List[List[Dict[str, str]]] = []

    def list_models(self) -> Dict[str, Any]:
        return {"available": True, "models": ["qwen2.5:3b"], "error": None, "endpoint": "stub://local"}

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 512,
        seed: Optional[int] = None,
        timeout_sec: float = 90.0,
    ) -> Dict[str, Any]:
        self.calls.append(messages)
        user_msg = messages[-1]["content"].lower()
        if "human" in user_msg and "animal" in user_msg:
            text = (
                "An animal is a living organism that breathes, consumes food, and can usually move, "
                "such as a dog, bird, or fish. A human is a specific type of animal known for advanced "
                "language, tool use, and complex reasoning."
            )
        elif "photosynthesis" in user_msg:
            text = (
                "Photosynthesis is the process plants use to turn sunlight, water, and carbon dioxide "
                "into sugar for energy and release oxygen."
            )
        else:
            text = "Clear response directly addressing the user's request."
        return {
            "response_text": text,
            "response_time_sec": 0.15,
            "tokens": {"prompt_tokens": 45, "eval_tokens": 30, "total_tokens": 75},
            "status": "completed",
            "done_reason": "stop",
            "error": None,
        }


class TestSkillRoutingAndVerificationRegression(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmpdir.name)
        self.memory = MemoryManager(db_path=self.ws / "mem.sqlite")
        self.gate = PermissionGate(workspace_root=self.ws)
        self.tool_reg = ToolRegistry.with_builtins(workspace_root=self.ws)
        self.skill_reg = SkillRegistry.with_builtins()
        self.engine = CognitiveEngine(
            workspace_root=self.ws,
            memory=self.memory,
            permission_gate=self.gate,
            tool_registry=self.tool_reg,
            skill_registry=self.skill_reg,
        )

    def tearDown(self) -> None:
        self.memory.close()
        self._tmpdir.cleanup()

    def _run_case(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # Reset attempt list cleanly via fresh engine instance per isolated scenario
        ws_sub = self.ws / f"case_{abs(hash(prompt)) % 100000}"
        ws_sub.mkdir(parents=True, exist_ok=True)
        mem = MemoryManager(db_path=ws_sub / "mem.sqlite")
        try:
            gate = PermissionGate(workspace_root=ws_sub)
            eng = CognitiveEngine(
                workspace_root=ws_sub,
                memory=mem,
                permission_gate=gate,
                tool_registry=ToolRegistry.with_builtins(workspace_root=ws_sub),
                skill_registry=SkillRegistry.with_builtins(),
            )
            state = eng.process(prompt, context=context)
            selected_skills = [
                step.split(":", 1)[1]
                for step in (state.execution.steps_executed if state.execution else [])
                if step.startswith("skill:")
            ]
            executed_tools = [att.action_name for att in eng.executor.attempts]
            return {
                "state": state,
                "skills": selected_skills,
                "tools": executed_tools,
            }
        finally:
            mem.close()

    def test_all_10_regression_scenarios_route_selectively_and_report_truthful_verification(self):
        cases_summary: List[RoutingVerificationCase] = []

        # 1. Simple word definition (exact bug trigger from cmp-bb2415df66)
        r1 = self._run_case("What is human and animal in simple word meaning?")
        st1 = r1["state"]
        self.assertEqual(st1.comprehension.intent_type, "simple_factual")
        self.assertTrue(st1.comprehension.direct_response_eligible)
        self.assertEqual(st1.active_dimensions, ["IQ"])
        self.assertEqual(r1["skills"], [])
        self.assertEqual(r1["tools"], [])
        self.assertFalse(st1.execution.verification_performed)
        self.assertFalse(st1.execution.task_outcome_verified)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-01", st1.comprehension.intent_type, "simple_factual", r1["skills"], r1["tools"],
                [], [], r1["skills"] == [], False, False, False, True, st1.decision.confidence
            )
        )

        # 2. Explain a scientific concept simply ('photosynthesis' must not match 'os' -> DQ)
        r2 = self._run_case("Explain photosynthesis simply")
        st2 = r2["state"]
        self.assertEqual(st2.comprehension.intent_type, "explanation_educational")
        self.assertTrue(st2.comprehension.direct_response_eligible)
        self.assertEqual(st2.active_dimensions, ["IQ"])
        self.assertNotIn("DQ", st2.active_dimensions)
        self.assertEqual(r2["skills"], [])
        self.assertEqual(r2["tools"], [])
        self.assertFalse(st2.execution.verification_performed)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-02", st2.comprehension.intent_type, "explanation_educational", r2["skills"], r2["tools"],
                [], [], r2["skills"] == [], False, False, False, True, st2.decision.confidence
            )
        )

        # 3. Solve a mathematical problem (must run safe_math without heavy dev skills)
        r3 = self._run_case("Solve the calculation (240 - 45) / 1.5")
        st3 = r3["state"]
        self.assertEqual(st3.comprehension.intent_type, "analytical_reasoning")
        self.assertIn("IQ", st3.active_dimensions)
        self.assertIn("MQ", st3.active_dimensions)
        self.assertNotIn("Creative-CQ", st3.active_dimensions)
        self.assertEqual(r3["skills"], [])
        self.assertEqual(r3["tools"], ["safe_math"])
        self.assertTrue(st3.execution.verification_performed)
        self.assertTrue(st3.execution.task_outcome_verified)
        self.assertIn("130", st3.response_text)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-03", st3.comprehension.intent_type, "analytical_reasoning", r3["skills"], r3["tools"],
                [], [], r3["skills"] == [], True, False, True, True, st3.decision.confidence
            )
        )

        # 4. Write a professional email (drafting skill OK; ZERO code tools; unverified draft explicitly reported)
        r4 = self._run_case(
            "Write a professional email to our client explaining a timeline delay and next milestones"
        )
        st4 = r4["state"]
        self.assertEqual(st4.comprehension.intent_type, "creative")
        self.assertEqual(st4.comprehension.domain, "communication")
        self.assertIn("EQ", st4.active_dimensions)
        self.assertIn("SQ", st4.active_dimensions)
        self.assertEqual(r4["skills"], ["context-aware-communication"])
        self.assertEqual(r4["tools"], [])
        self.assertFalse(st4.execution.verification_performed)
        self.assertFalse(st4.execution.task_outcome_verified)
        self.assertFalse(st4.execution.skill_artifact_verified)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-04", st4.comprehension.intent_type, "creative", r4["skills"], r4["tools"],
                [], [], r4["skills"] == ["context-aware-communication"], False, False, False, True, st4.decision.confidence
            )
        )

        # 5. Design a website (triggers design/UX + code synthesis; AST artifact verified, task outcome NOT marked verified)
        r5 = self._run_case("Design a website for an eco-friendly bakery with responsive layout")
        st5 = r5["state"]
        self.assertEqual(st5.comprehension.intent_type, "creative")
        self.assertEqual(st5.comprehension.domain, "design")
        self.assertIn("Creative-CQ", st5.active_dimensions)
        self.assertIn("DQ", st5.active_dimensions)
        self.assertEqual(
            r5["skills"],
            ["problem-decomposition", "ui-ux-architecture-design", "code-synthesis-and-qa"],
        )
        self.assertIn("code_static_analyzer", r5["tools"])
        self.assertTrue(st5.execution.skill_artifact_verified)
        self.assertFalse(st5.execution.task_outcome_verified)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-05", st5.comprehension.intent_type, "creative", r5["skills"], r5["tools"],
                [], [], True, True, True, False, True, st5.decision.confidence
            )
        )

        # 6. Debug a Python program (runs debugging/root-cause; does NOT invent unrelated UI blueprints)
        r6 = self._run_case(
            "Debug this Python program that throws a syntax error",
            context={"code": "def broken(x)\n    return x + 1\n"},
        )
        st6 = r6["state"]
        self.assertEqual(st6.comprehension.intent_type, "technical")
        self.assertIn("DQ", st6.active_dimensions)
        self.assertIn("AQ", st6.active_dimensions)
        self.assertNotIn("ui-ux-architecture-design", r6["skills"])
        self.assertNotIn("code-synthesis-and-qa", r6["skills"])
        cases_summary.append(
            RoutingVerificationCase(
                "REG-06", st6.comprehension.intent_type, "technical", r6["skills"], r6["tools"],
                [], [], True, bool(r6["tools"]), bool(r6["tools"]), False, True, st6.decision.confidence
            )
        )

        # 7. Research an unfamiliar technology (direct epistemic reasoning + PQ gap awareness, zero code tools)
        r7 = self._run_case("Research the unfamiliar technology WebGPU compute shaders")
        st7 = r7["state"]
        self.assertEqual(st7.comprehension.intent_type, "research")
        self.assertTrue(st7.comprehension.direct_response_eligible)
        self.assertIn("PQ", st7.active_dimensions)
        self.assertEqual(r7["skills"], [])
        self.assertEqual(r7["tools"], [])
        cases_summary.append(
            RoutingVerificationCase(
                "REG-07", st7.comprehension.intent_type, "research", r7["skills"], r7["tools"],
                [], [], r7["skills"] == [], False, False, False, True, st7.decision.confidence
            )
        )

        # 8. Develop a new practical skill (skill_development planning, respects approval invariants)
        r8 = self._run_case("Develop a new practical skill for auditing TOML deployment configs")
        st8 = r8["state"]
        self.assertEqual(st8.comprehension.intent_type, "skill_development")
        self.assertIn("Creative-CQ", st8.active_dimensions)
        self.assertIn("DQ", st8.active_dimensions)
        self.assertEqual(r8["skills"], ["problem-decomposition", "task-planning-and-orchestration"])
        self.assertEqual(r8["tools"], [])
        cases_summary.append(
            RoutingVerificationCase(
                "REG-08", st8.comprehension.intent_type, "skill_development", r8["skills"], r8["tools"],
                [], [], True, False, False, False, True, st8.decision.confidence
            )
        )

        # 9. Create a specialized tool (tool_development executes decomposition + synthesis + verification)
        r9 = self._run_case("Create a specialized tool to normalize ISO timestamps cleanly")
        st9 = r9["state"]
        self.assertEqual(st9.comprehension.intent_type, "tool_development")
        self.assertIn("Creative-CQ", st9.active_dimensions)
        self.assertIn("DQ", st9.active_dimensions)
        self.assertEqual(
            r9["skills"],
            ["problem-decomposition", "code-synthesis-and-qa", "debugging-and-verification"],
        )
        self.assertIn("code_static_analyzer", r9["tools"])
        self.assertTrue(st9.execution.skill_artifact_verified)
        self.assertFalse(st9.execution.task_outcome_verified)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-09", st9.comprehension.intent_type, "tool_development", r9["skills"], r9["tools"],
                [], [], True, True, True, False, True, st9.decision.confidence
            )
        )

        # 10. Handle a complex multi-stage problem
        r10 = self._run_case(
            "Handle a complex multi-stage problem: migrate legacy database to partitioned tables with verification and rollback"
        )
        st10 = r10["state"]
        self.assertEqual(st10.comprehension.intent_type, "multi_stage_operational")
        self.assertEqual(st10.comprehension.complexity_level, "high")
        self.assertIn("IQ", st10.active_dimensions)
        self.assertIn("DQ", st10.active_dimensions)
        self.assertEqual(r10["skills"], ["problem-decomposition", "task-planning-and-orchestration"])
        self.assertFalse(st10.execution.task_outcome_verified)
        cases_summary.append(
            RoutingVerificationCase(
                "REG-10", st10.comprehension.intent_type, "multi_stage_operational", r10["skills"], r10["tools"],
                [], [], True, False, False, False, True, st10.decision.confidence
            )
        )

        metrics = compute_routing_and_verification_metrics(cases_summary)
        self.assertEqual(metrics["total_cases"], 10)
        self.assertEqual(metrics["intent_classification_accuracy"], 1.0)
        self.assertEqual(metrics["skill_selection_accuracy"], 1.0)
        self.assertEqual(metrics["unnecessary_skill_activation_rate"], 0.0)
        self.assertEqual(metrics["unnecessary_tool_use_rate"], 0.0)

    def test_separated_verification_semantics_never_equate_execution_with_verified(self):
        orch = SkillOrchestrator(self.skill_reg, ExecutionEngine_helper := self.engine.executor)
        pipe = orch.run_pipeline(
            ["problem-decomposition", "ui-ux-architecture-design", "code-synthesis-and-qa"],
            SkillInput(objective="Design a responsive portal dashboard"),
        )
        self.assertTrue(pipe["success"])
        s0 = pipe["steps"][0]["output"]
        s1 = pipe["steps"][1]["output"]
        s2 = pipe["steps"][2]["output"]

        # Structural/prose skills ran cleanly but had NO objective verifier -> must NOT claim verified=True
        self.assertTrue(s0.skill_execution_succeeded)
        self.assertFalse(s0.verification_performed)
        self.assertFalse(s0.skill_artifact_verified)
        self.assertFalse(s0.user_task_outcome_verified)
        self.assertFalse(s0.verified)

        self.assertTrue(s1.skill_execution_succeeded)
        self.assertFalse(s1.verification_performed)
        self.assertFalse(s1.skill_artifact_verified)
        self.assertFalse(s1.user_task_outcome_verified)
        self.assertFalse(s1.verified)

        # Code synthesis passed AST check (artifact verified), yet end-user UI outcome wasn't tested
        self.assertTrue(s2.skill_execution_succeeded)
        self.assertTrue(s2.verification_performed)
        self.assertTrue(s2.skill_artifact_verified)
        self.assertFalse(s2.user_task_outcome_verified)
        self.assertTrue(s2.verified)
        self.assertIn("code_static_analyzer:ast_ok", s2.verification_evidence)
        self.assertEqual(len(pipe["skill_verification_states"]), 3)

    def test_evaluator_penalizes_over_routing_and_separates_heuristics_from_ground_truth(self):
        # Simulate the old cmp-bb2415df66 failure inside analyze_comparison and confirm hard penalty
        over_routed_zero = {
            "mode": "zero",
            "status": "completed",
            "response_text": "Human means a person and animal means a non-human living creature.",
            "intent_classification": {"intent_type": "simple_factual", "complexity_level": "low"},
            "skills_activated": [
                {"skill_name": "code-synthesis-and-qa", "skill_execution_succeeded": True, "skill_artifact_verified": True},
                {"skill_name": "context-aware-communication", "skill_execution_succeeded": True, "skill_artifact_verified": False},
            ],
            "tools_executed": [{"tool_name": "code_static_analyzer", "success": True}],
            "verification_summary": {"verification_performed": True, "skill_artifact_verified": True, "task_outcome_verified": False},
        }
        normal_clean = {
            "mode": "normal",
            "status": "completed",
            "response_text": "In simple words, a human is a person, while an animal is any living creature in the animal kingdom.",
        }
        penalized = analyze_comparison(
            question="What is human and animal in simple word meaning?",
            normal_mode=normal_clean,
            zero_mode=over_routed_zero,
            ground_truth={
                "expected_terms": ["human", "animal", "living", "person"],
                "allowed_skills": [],
                "allowed_tools": [],
                "expected_intent": "simple_factual",
            },
        )
        self.assertEqual(penalized["evaluation_source"], "automated_heuristic")
        self.assertFalse(penalized["is_ground_truth"])
        self.assertLess(penalized["routing_metrics"]["skill_selection_accuracy"], 0.5)
        self.assertEqual(penalized["routing_metrics"]["unnecessary_tool_use_rate"], 1.0)
        rel_dim = next(d for d in penalized["dimensions"] if d["key"] == "skill_tool_relevance")
        self.assertEqual(rel_dim["zero_score"], 0)

        # Now test fixed live DualModeComparator with _EchoStubRuntime across 2 repetitions
        stub = _EchoStubRuntime()
        comp = DualModeComparator(workspace_root=self.ws, client=stub)
        try:
            rep = comp.run_repeated_comparison(
                question="What is human and animal in simple word meaning?",
                config=DualModeConfig(model="qwen2.5:3b", temperature=0.2, seed=7),
                repetitions=2,
                ground_truth_overrides={
                    "expected_terms": ["human", "animal", "living"],
                    "allowed_skills": [],
                    "allowed_tools": [],
                    "expected_intent": "simple_factual",
                },
            )
            self.assertEqual(rep["repetitions"], 2)
            self.assertTrue(rep["routing_consistent"])
            run0 = rep["runs"][0]
            self.assertEqual(run0["zero_mode"]["skills_activated"], [])
            self.assertEqual(run0["zero_mode"]["tools_executed"], [])
            self.assertEqual(run0["automated_analysis"]["routing_metrics"]["skill_selection_accuracy"], 1.0)
            self.assertEqual(run0["automated_analysis"]["routing_metrics"]["unnecessary_tool_use_rate"], 0.0)
            self.assertEqual(run0["automated_analysis"]["confidence_and_uncertainty"]["confidence_level"], "high")
            self.assertIn("token_efficiency", run0["automated_analysis"]["routing_metrics"])

            # Verify compact ZERO prompt (no bloated compliance dump or internal skill slug leaks)
            zero_msgs = [call for call in stub.calls if len(call) > 1 and call[0]["role"] == "system"]
            self.assertGreaterEqual(len(zero_msgs), 1)
            sys_prompt = zero_msgs[0][0]["content"]
            self.assertLess(len(sys_prompt), 220)
            self.assertNotIn("code-synthesis-and-qa", sys_prompt)
            self.assertNotIn("CORE-004", sys_prompt)
            # Clean direct routing ties baseline (3 vs 3) instead of inflating score
            rel_direct = next(d for d in run0["automated_analysis"]["dimensions"] if d["key"] == "skill_tool_relevance")
            self.assertEqual(rel_direct["zero_score"], 3)

            # Confirm leaked internal skill slug in output is penalized in usefulness
            leaked_eval = analyze_comparison(
                question="Design a website for a bakery",
                normal_mode={"mode": "normal", "status": "completed", "response_text": "## Home\n- Menu\n- Contact"},
                zero_mode={
                    "mode": "zero",
                    "status": "completed",
                    "response_text": "1. Home page\n2. The code-synthesis-and-qa workflow handles layout.",
                    "intent_classification": {"intent_type": "creative"},
                    "skills_activated": [],
                    "tools_executed": [],
                },
            )
            use_dim = next(d for d in leaked_eval["dimensions"] if d["key"] == "practical_usefulness")
            self.assertEqual(use_dim["zero_score"], 2)
            self.assertIn("Leaked internal identifier", use_dim["zero_observation"])
        finally:
            comp.store.close()

        # Verify security-and-sandbox-audit activates only when code + security audit intent match
        sec_hit = self._run_case(
            "Run a security audit and secret scan on this Python snippet",
            context={"code": "import os\ndef f():\n    return os.system('ls')\n"},
        )
        self.assertIn("security-and-sandbox-audit", sec_hit["skills"])
        self.assertTrue(sec_hit["state"].execution.skill_artifact_verified)

        sec_conceptual = self._run_case("What is a sandbox in simple word meaning?")
        self.assertEqual(sec_conceptual["skills"], [])


if __name__ == "__main__":
    unittest.main()
