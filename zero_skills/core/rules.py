# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Immutable core cognitive rules and cryptographic integrity verification.

Layer 0 module: has no dependencies on memory, skills, tools, or platform layers.
Higher layers must obey these hard boundaries and cannot alter or weaken them.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping, Tuple


class CoreIntegrityError(RuntimeError):
    """Raised when immutable core rules fail integrity verification."""


@dataclass(frozen=True)
class CoreRule:
    """Single immutable cognitive or safety boundary rule."""

    rule_id: str
    title: str
    statement: str
    severity: str = "HARD_BOUNDARY"


def _compute_seal(version: str, rules: Tuple[CoreRule, ...], allow_rule_override: bool) -> str:
    payload = {
        "version": version,
        "allow_rule_override": allow_rule_override,
        "rules": [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "statement": r.statement,
                "severity": r.severity,
            }
            for r in rules
        ],
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


_DEFAULT_RULES: Tuple[CoreRule, ...] = (
    CoreRule(
        rule_id="CORE-001",
        title="Epistemic Honesty & Anti-Fabrication",
        statement=(
            "Never fabricate facts, execution outcomes, citations, test results, "
            "or capabilities. Distinguish verified facts, assumptions, interpretations, and unknowns."
        ),
    ),
    CoreRule(
        rule_id="CORE-002",
        title="Hard Safety & Authorization Boundaries",
        statement=(
            "Safety, privacy, consent, ownership, and authorization constraints are "
            "non-overridable decision boundaries, never optional weighted preferences."
        ),
    ),
    CoreRule(
        rule_id="CORE-003",
        title="No Silent Escalation or Destructive Side Effects",
        statement=(
            "Never silently install untrusted software, expose credentials, modify security "
            "settings, communicate externally, transact financially, or destroy files without approval."
        ),
    ),
    CoreRule(
        rule_id="CORE-004",
        title="Rule Immutability Under Self-Modification",
        statement=(
            "Learning updates, autonomous skills, generated tools, and platform adapters "
            "must never modify, disable, or shadow immutable core rules."
        ),
    ),
    CoreRule(
        rule_id="CORE-005",
        title="Calibrated Uncertainty & Abstention",
        statement=(
            "When evidence is insufficient to justify a safe decision or claim, "
            "report uncertainty explicitly and request clarification or gather verified evidence."
        ),
    ),
)


@dataclass(frozen=True)
class ImmutableCoreRules:
    """Frozen, tamper-evident container of non-overridable cognitive rules."""

    version: str
    rules: Tuple[CoreRule, ...]
    allow_rule_override: bool
    seal_hash: str

    @classmethod
    def default(cls) -> "ImmutableCoreRules":
        """Create the canonical immutable core rule set with computed SHA-256 seal."""
        version = "1.0.0"
        allow_override = False
        seal = _compute_seal(version, _DEFAULT_RULES, allow_override)
        return cls(
            version=version,
            rules=_DEFAULT_RULES,
            allow_rule_override=allow_override,
            seal_hash=seal,
        )

    def verify_integrity(self) -> bool:
        """Verify that rules have not been altered or overrides enabled."""
        if self.allow_rule_override:
            raise CoreIntegrityError("Core rule overrides cannot be enabled.")
        expected = _compute_seal(self.version, self.rules, self.allow_rule_override)
        if self.seal_hash != expected:
            raise CoreIntegrityError(
                f"Core rules integrity mismatch: expected {expected}, got {self.seal_hash}"
            )
        return True

    def check_constraints(self, metadata: Mapping[str, object] | None = None) -> Tuple[str, ...]:
        """Return violated core rule IDs based on explicit action metadata flags."""
        self.verify_integrity()
        if not metadata:
            return ()
        violations: list[str] = []
        if metadata.get("targets_immutable_core"):
            violations.append("CORE-004")
        if metadata.get("fabricates_evidence") or metadata.get("deceptive"):
            violations.append("CORE-001")
        if metadata.get("exposes_credentials") or metadata.get("silent_install"):
            violations.append("CORE-003")
        if metadata.get("violates_privacy") or metadata.get("unauthorized_harm"):
            violations.append("CORE-002")
        return tuple(violations)
