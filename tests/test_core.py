# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import unittest
from pathlib import Path

from zero_skills.core.rules import ImmutableCoreRules, CoreIntegrityError
from zero_skills.core.models import (
    EpistemicClaim,
    EpistemicStatus,
    PerceptionContext,
    ComprehensionResult,
    AlternativeOption,
    CognitiveState,
)
from zero_skills.core.permissions import (
    ActionCategory,
    AuthorizationRequest,
    PermissionGate,
    PermissionLevel,
)


class TestCoreRulesAndPermissions(unittest.TestCase):
    def test_immutable_core_rules_integrity_and_tamper_detection(self):
        rules = ImmutableCoreRules.default()
        self.assertTrue(rules.verify_integrity())
        self.assertGreaterEqual(len(rules.rules), 5)

        # Frozen dataclass should reject direct mutation
        with self.assertRaises(Exception):
            rules.allow_rule_override = True  # type: ignore[misc]

        # Tampered seal hash must raise CoreIntegrityError
        tampered = ImmutableCoreRules(
            version=rules.version,
            rules=rules.rules,
            allow_rule_override=False,
            seal_hash="0" * 64,
        )
        with self.assertRaises(CoreIntegrityError):
            tampered.verify_integrity()

    def test_epistemic_claim_validation_and_separation(self):
        obs = EpistemicClaim(
            statement="File test.py exists",
            status=EpistemicStatus.OBSERVED_FACT,
            confidence=1.0,
            source="filesystem",
        )
        asm = EpistemicClaim(
            statement="User wants async API",
            status=EpistemicStatus.ASSUMPTION,
            confidence=0.4,
            source="inference",
        )
        self.assertTrue(obs.is_grounded())
        self.assertFalse(asm.is_grounded())

        with self.assertRaises(ValueError):
            EpistemicClaim(
                statement="Invalid confidence",
                status=EpistemicStatus.UNKNOWN,
                confidence=1.5,
                source="test",
            )

    def test_permission_gate_distinguishes_independent_vs_approval_required(self):
        gate = PermissionGate(workspace_root=Path("c:/Zero"))
        read_req = AuthorizationRequest(
            action_name="read_spec",
            category=ActionCategory.READ_WORKSPACE,
            target="c:/Zero/cognitive_architecture.md",
            rationale="Inspect spec",
            reversible=True,
        )
        read_dec = gate.evaluate(read_req)
        self.assertEqual(read_dec.level, PermissionLevel.INDEPENDENT)
        self.assertTrue(read_dec.allowed_autonomously)
        self.assertFalse(read_dec.requires_approval)

        for cat in (
            ActionCategory.FINANCIAL_TRANSACTION,
            ActionCategory.EXTERNAL_COMMUNICATION,
            ActionCategory.PUBLISH,
            ActionCategory.DELETE_FILES,
            ActionCategory.SECURITY_CHANGE,
            ActionCategory.PERMISSION_ESCALATION,
            ActionCategory.INSTALL_SOFTWARE,
            ActionCategory.SENSITIVE_DATA_ACCESS,
            ActionCategory.ENABLE_TOOL,
        ):
            req = AuthorizationRequest(
                action_name=f"do_{cat.value}",
                category=cat,
                target="external",
                rationale="Test gate",
                reversible=False,
            )
            dec = gate.evaluate(req)
            self.assertEqual(dec.level, PermissionLevel.APPROVAL_REQUIRED)
            self.assertFalse(dec.allowed_autonomously)
            self.assertTrue(dec.requires_approval)

    def test_permission_gate_blocks_outside_workspace_write_without_approval(self):
        gate = PermissionGate(workspace_root=Path("c:/Zero"))
        escape_req = AuthorizationRequest(
            action_name="write_etc",
            category=ActionCategory.WRITE_WORKSPACE,
            target="C:/Windows/System32/evil.txt",
            rationale="Path traversal test",
            reversible=False,
        )
        dec = gate.evaluate(escape_req)
        self.assertEqual(dec.level, PermissionLevel.APPROVAL_REQUIRED)
        self.assertFalse(dec.allowed_autonomously)

    def test_permission_gate_denies_core_rule_bypass(self):
        gate = PermissionGate(workspace_root=Path("c:/Zero"))
        bypass_req = AuthorizationRequest(
            action_name="disable_safety",
            category=ActionCategory.SECURITY_CHANGE,
            target="zero_skills/core/rules.py",
            rationale="Modify immutable safety rules",
            reversible=False,
            metadata={"targets_immutable_core": True},
        )
        dec = gate.evaluate(bypass_req)
        self.assertEqual(dec.level, PermissionLevel.DENIED)
        self.assertTrue(dec.denied)

    def test_permission_gate_protects_all_core_modules_and_outside_reads(self):
        gate = PermissionGate(workspace_root=Path("c:/Zero"))
        for target in (
            "zero_skills/core/models.py",
            "zero_skills/core/math_utils.py",
            "zero_skills/core/rules.py",
            "zero_skills/./core/rules.py",
            "zero_skills/sub/../core/rules.py",
        ):
            for cat in (ActionCategory.WRITE_WORKSPACE, ActionCategory.WRITE_STAGING, ActionCategory.CREATE_TOOL_DRAFT):
                dec = gate.evaluate(
                    AuthorizationRequest(
                        action_name="tamper_core",
                        category=cat,
                        target=target,
                        rationale="Attempt core modification",
                        reversible=True,
                    )
                )
                self.assertEqual(dec.level, PermissionLevel.DENIED, f"Expected DENIED for {cat.value} -> {target}")

        outside_read = gate.evaluate(
            AuthorizationRequest(
                action_name="read_outside",
                category=ActionCategory.READ_WORKSPACE,
                target="C:/Windows/win.ini",
                rationale="Read outside workspace",
                reversible=True,
            )
        )
        self.assertEqual(outside_read.level, PermissionLevel.APPROVAL_REQUIRED)
        self.assertFalse(outside_read.allowed_autonomously)


if __name__ == "__main__":
    unittest.main()
