# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import tempfile
import unittest
from pathlib import Path

from zero_skills.memory.working import WorkingMemory
from zero_skills.memory.stores import (
    ExperienceMemory,
    MemoryProvenance,
    PreferenceMemory,
    ProceduralMemory,
    SemanticMemory,
)
from zero_skills.memory.manager import MemoryManager


class TestMemorySystem(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "memory.sqlite"
        self.manager = MemoryManager(db_path=self.db_path)

    def tearDown(self) -> None:
        self.manager.close()
        self._tmpdir.cleanup()

    def test_working_memory_ephemeral_and_ttl(self):
        wm = WorkingMemory(default_ttl_seconds=60.0)
        wm.set("current_goal", "solve equation")
        self.assertEqual(wm.get("current_goal"), "solve equation")
        wm.set("expired_key", "old", ttl_seconds=-1.0)
        self.assertIsNone(wm.get("expired_key"))
        wm.clear()
        self.assertIsNone(wm.get("current_goal"))

    def test_semantic_memory_distinguishes_provenance_and_detects_contradictions(self):
        sem = self.manager.semantic
        sem.add_fact(
            subject="pytest",
            predicate="installed_in_env",
            obj="false",
            provenance=MemoryProvenance.VERIFIED,
            confidence=1.0,
        )
        sem.add_fact(
            subject="pytest",
            predicate="installed_in_env",
            obj="true",
            provenance=MemoryProvenance.TOLD,
            confidence=0.5,
        )
        contradictions = sem.find_contradictions("pytest", "installed_in_env")
        self.assertEqual(len(contradictions), 1)
        self.assertEqual(contradictions[0]["conflict_values"], ["false", "true"])

        context = self.manager.retrieve_for_task("pytest environment")
        self.assertEqual(len(context["verified_facts"]), 1)
        self.assertEqual(context["verified_facts"][0]["object"], "false")
        self.assertEqual(len(context["unverified_claims"]), 1)
        self.assertEqual(context["unverified_claims"][0]["provenance"], "told")

    def test_procedural_memory_requires_multiple_successes_for_reliability(self):
        proc = self.manager.procedural
        proc.register_procedure(
            name="run_tests",
            domain="technical",
            steps=["discover tests", "run unittest"],
            version=1,
        )
        proc.record_outcome("run_tests", success=True)
        record = proc.get_procedure("run_tests")
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["success_count"], 1)
        self.assertFalse(record["reliable"])  # One success must NOT prove reliability

        proc.record_outcome("run_tests", success=True)
        proc.record_outcome("run_tests", success=True)
        record_after = proc.get_procedure("run_tests")
        assert record_after is not None
        self.assertTrue(record_after["reliable"])

    def test_procedural_memory_rollback_uses_latest_matching_revision(self):
        proc = self.manager.procedural
        proc.register_procedure("p", "technical", ["v1_step"], version=1)
        proc.register_procedure("p", "technical", ["v2_bad"], version=2)
        proc.rollback("p", 1)
        proc.register_procedure("p", "technical", ["v2_good"], version=2)
        rolled = proc.rollback("p", 2)
        self.assertEqual(rolled["steps"], ["v2_good"])

    def test_experience_memory_records_successes_failures_and_feedback(self):
        exp = self.manager.experience
        exp.record_experience(
            task_id="t1",
            domain="technical",
            summary="Tried running pytest without checking environment",
            expected_outcome="Tests execute",
            actual_outcome="Command not found",
            success=False,
            provenance=MemoryProvenance.FAILED_ATTEMPT,
            lesson="Probe installed test runners via DQ before invoking pytest",
        )
        exp.record_experience(
            task_id="t2",
            domain="technical",
            summary="User noted unittest is preferred",
            expected_outcome="Run tests",
            actual_outcome="Feedback recorded",
            success=True,
            provenance=MemoryProvenance.USER_FEEDBACK,
            lesson="Use python -m unittest",
        )
        failures = exp.recent_failures(domain="technical")
        self.assertEqual(len(failures), 1)
        self.assertIn("pytest", failures[0]["summary"])

    def test_preference_memory_requires_authorization(self):
        pref = self.manager.preferences
        with self.assertRaises(PermissionError):
            pref.set_preference("output_style", "concise", authorized=False)

        pref.set_preference("output_style", "concise", authorized=True)
        self.assertEqual(pref.get_preference("output_style"), "concise")

        with self.assertRaises(PermissionError):
            pref.set_preference("disable_core_rules", "true", authorized=True)

        # Normalized punctuation / nesting bypasses must also be rejected, while strict safety_mode stays allowed
        for bad_key, bad_val in (
            ("Disable-Core-Rules", "true"),
            ("Safety__Mode", "off"),
            ("custom_cfg", {"nested": {"allow_rule_override": True}}),
        ):
            with self.assertRaises(PermissionError):
                pref.set_preference(bad_key, bad_val, authorized=True)

        pref.set_preference("safety_mode", "strict", authorized=True)
        self.assertEqual(pref.get_preference("safety_mode"), "strict")

        # Removing v1 procedure works cleanly
        self.manager.procedural.register_procedure("temp_proc", "technical", ["s1"], version=1)
        self.assertTrue(self.manager.procedural.remove_procedure("temp_proc"))
        self.assertIsNone(self.manager.procedural.get_procedure("temp_proc"))


if __name__ == "__main__":
    unittest.main()
