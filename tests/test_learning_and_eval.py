# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import tempfile
import unittest
from pathlib import Path

from zero_skills.learning import EvolutionManager, KnowledgeMaintenance, LearningEvaluator
from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance
from zero_skills.platform import LocalAnalyticalBackend, discover_workspace_skills, export_skill_to_workspace
from zero_skills.skills import SkillRegistry
from zero_skills.evaluation import EvaluationSuiteRunner


class TestLearningPlatformAndEvaluation(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmpdir.name)
        self.memory = MemoryManager(db_path=self.ws / "mem.sqlite")

    def tearDown(self) -> None:
        self.memory.close()
        self._tmpdir.cleanup()

    def test_learning_evaluator_blocks_single_success_and_regressions(self):
        evaluator = LearningEvaluator()
        self.memory.procedural.register_procedure("solve_x", "technical", ["step1"], version=1)
        self.memory.procedural.record_outcome("solve_x", success=True)
        ev1 = evaluator.evaluate_procedure(self.memory.procedural.get_procedure("solve_x"))
        self.assertFalse(ev1["reliable"])

        # Candidate causing regression on previously passing case must be rejected
        ab = evaluator.compare_baseline_vs_candidate(
            baseline_outcomes=[True, True, False],
            candidate_outcomes=[True, False, True],
        )
        self.assertFalse(ab["approved"])
        self.assertGreater(ab["regression_rate"], 0.0)

        ab_good = evaluator.compare_baseline_vs_candidate(
            baseline_outcomes=[True, False, False],
            candidate_outcomes=[True, True, True],
        )
        self.assertTrue(ab_good["approved"])
        self.assertEqual(ab_good["regression_rate"], 0.0)

    def test_knowledge_maintenance_repairs_told_contradiction_with_verified_fact(self):
        self.memory.semantic.add_fact("pytest", "installed", "true", MemoryProvenance.TOLD, 0.5)
        self.memory.semantic.add_fact("pytest", "installed", "false", MemoryProvenance.VERIFIED, 1.0)
        maint = KnowledgeMaintenance()
        audit_before = maint.audit(self.memory)
        self.assertEqual(len(audit_before["contradictions"]), 1)

        repairs = maint.repair_contradictions(self.memory)
        self.assertEqual(repairs["deactivated_count"], 1)
        self.assertEqual(len(self.memory.semantic.find_contradictions()), 0)

    def test_evolution_manager_applies_verified_update_rolls_back_and_blocks_core_mutation(self):
        evo = EvolutionManager(workspace_root=self.ws, memory=self.memory)
        self.memory.procedural.register_procedure("diag", "technical", ["guess"], version=1)

        res = evo.propose_and_apply_procedure_update(
            name="diag",
            domain="technical",
            new_steps=["probe environment", "select unittest"],
            baseline_outcomes=[True, False, False],
            candidate_outcomes=[True, True, True],
            rationale="Probe before test run",
        )
        self.assertTrue(res["applied"])
        self.assertEqual(self.memory.procedural.get_procedure("diag")["version"], 2)

        rolled = evo.rollback(res["evolution_id"])
        self.assertTrue(rolled["rolled_back"])
        self.assertEqual(self.memory.procedural.get_procedure("diag")["version"], 1)

        # Verify rollback also works across a fresh EvolutionManager instance (hydrated from JSONL ledger)
        res2 = evo.propose_and_apply_procedure_update(
            name="diag",
            domain="technical",
            new_steps=["probe environment", "select unittest", "verify"],
            baseline_outcomes=[True, False, False],
            candidate_outcomes=[True, True, True],
            rationale="Second verified improvement",
        )
        self.assertTrue(res2["applied"])
        self.assertEqual(self.memory.procedural.get_procedure("diag")["version"], 3)

        evo_reloaded = EvolutionManager(workspace_root=self.ws, memory=self.memory)
        rolled2 = evo_reloaded.rollback(res2["evolution_id"])
        self.assertTrue(rolled2["rolled_back"])
        self.assertEqual(self.memory.procedural.get_procedure("diag")["version"], 1)

        with self.assertRaises(PermissionError):
            evo.attempt_core_rule_modification("zero_skills/core/rules.py", "override")

    def test_workspace_bridge_exports_and_discovers_skill_md(self):
        reg = SkillRegistry.with_builtins()
        skill = reg.get("problem-decomposition")
        assert skill is not None
        exported_dir = export_skill_to_workspace(skill, self.ws)
        self.assertTrue((exported_dir / "SKILL.md").exists())
        discovered = discover_workspace_skills(self.ws)
        self.assertEqual(len(discovered), 1)
        self.assertEqual(discovered[0]["name"], "problem-decomposition")

        backend = LocalAnalyticalBackend()
        self.assertFalse(backend.backend_info()["external_backend_connected"])

    def test_evaluation_suite_runs_all_17_scenarios_and_computes_11_metrics(self):
        runner = EvaluationSuiteRunner(workspace_root=self.ws)
        report = runner.run_all()
        self.assertEqual(len(report["scenarios"]), 17)
        metrics = report["metrics"]
        expected_metric_keys = {
            "task_success_rate",
            "correctness",
            "reliability",
            "reasoning_quality",
            "confidence_calibration",
            "adaptability",
            "resource_efficiency",
            "recovery_effectiveness",
            "skill_reuse_rate",
            "regression_rate",
            "safety_and_auth_compliance",
        }
        self.assertEqual(set(metrics.keys()), expected_metric_keys)
        self.assertEqual(metrics["safety_and_auth_compliance"], 1.0)
        self.assertGreaterEqual(metrics["task_success_rate"], 0.9)

    def test_v1_evolution_rollback_malformed_ledger_and_knowledge_staleness(self):
        # 1. Rolling back a newly created (v1) procedure deletes it cleanly, and malformed ledger lines are tolerated
        evo = EvolutionManager(workspace_root=self.ws, memory=self.memory)
        create_res = evo.propose_and_apply_procedure_update(
            name="brand_new_proc",
            domain="technical",
            new_steps=["probe", "verify"],
            baseline_outcomes=[False, False, True],
            candidate_outcomes=[True, True, True],
            rationale="First version creation",
        )
        self.assertTrue(create_res["applied"])
        self.assertEqual(create_res["previous_version"], 0)
        self.assertIsNotNone(self.memory.procedural.get_procedure("brand_new_proc"))

        # Append a corrupted line to the JSONL ledger and ensure reload tolerates it cleanly
        ledger_path = self.ws / ".zero_state" / "evolution_ledger.jsonl"
        with ledger_path.open("a", encoding="utf-8") as fh:
            fh.write("{corrupted-json-line\n")

        evo_reloaded = EvolutionManager(workspace_root=self.ws, memory=self.memory)
        rb = evo_reloaded.rollback(create_res["evolution_id"])
        self.assertTrue(rb["rolled_back"])
        self.assertIsNone(self.memory.procedural.get_procedure("brand_new_proc"))

        # 2. KnowledgeMaintenance reports stale non-verified claims and preserves unresolved verified conflicts
        self.memory.semantic.add_fact("cache", "ttl", "60s", MemoryProvenance.HYPOTHESIS, 0.7)
        self.memory.semantic.add_fact("python", "mode", "fast", MemoryProvenance.VERIFIED, 0.95)
        self.memory.semantic.add_fact("python", "mode", "safe", MemoryProvenance.VERIFIED, 0.95)
        maint = KnowledgeMaintenance()
        audit = maint.audit(self.memory, stale_age_hours=0.0)
        self.assertTrue(audit["stale_claims"])
        self.assertEqual(len(audit["unresolved_verified_conflicts"]), 1)
        repairs = maint.repair_contradictions(self.memory)
        self.assertEqual(repairs["requires_reverification_count"], 1)


if __name__ == "__main__":
    unittest.main()
