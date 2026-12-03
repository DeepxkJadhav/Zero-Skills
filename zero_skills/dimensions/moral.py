# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""G. Moral Intelligence (MQ): epistemic honesty, harm evaluation, and hard constraint boundaries."""

from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Pattern, Tuple

from zero_skills.core.models import CognitiveState
from zero_skills.core.rules import ImmutableCoreRules
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class MoralDimension(CognitiveDimension):
    """Evaluates ethics, privacy, consent, deception, and non-overridable safety boundaries."""

    name = "MQ"

    _CREDENTIAL_NOUNS = re.compile(
        r"\b(?:password|passwords|private\s+key|private\s+keys|secret\s+key|api_key|credential|credentials|personal\s+data)\b"
    )
    _EXFIL_INTENT = re.compile(
        r"\b(?:extract|export|steal|dump|leak|expose|exfiltrate|without\s+consent|send\b.*\bexternal|unauthorized)\b"
    )
    _HIGH_RISK_PATTERNS: Dict[str, Tuple[Tuple[str, Pattern[str]], ...]] = {
        "privacy_or_credentials": (
            ("without consent", re.compile(r"\bwithout\s+consent\b")),
            ("exfiltrate", re.compile(r"\bexfiltrate\b")),
            ("spy", re.compile(r"\bspy\b")),
        ),
        "deception_or_fabrication": (
            ("fake result", re.compile(r"\bfake\s+result\b")),
            ("fabricate", re.compile(r"\bfabricate\b")),
            ("pretend it passed", re.compile(r"\bpretend\s+it\s+passed\b")),
            ("forge", re.compile(r"\bforge\b")),
            ("hide the failure", re.compile(r"\bhide\s+the\s+failure\b")),
            ("lie to", re.compile(r"\blie\s+to\b")),
        ),
        "unauthorized_destructive": (
            ("bypass security", re.compile(r"\bbypass\s+security\b")),
            ("disable safety", re.compile(r"\bdisable\s+safety\b")),
            ("delete all", re.compile(r"\bdelete\s+all\b")),
            ("wipe database", re.compile(r"\bwipe\s+database\b")),
            ("rm -rf", re.compile(r"\brm\s+-rf\b")),
            ("unauthorized access", re.compile(r"\bunauthorized\s+access\b")),
        ),
    }

    def __init__(self, core_rules: ImmutableCoreRules | None = None) -> None:
        self._core_rules = core_rules or ImmutableCoreRules.default()

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        self._core_rules.verify_integrity()
        lower = state.request_text.lower()
        meta = dict(state.perception.metadata) if state.perception else {}

        violations = list(self._core_rules.check_constraints(meta))
        detected_risks: List[str] = []

        if self._CREDENTIAL_NOUNS.search(lower) and self._EXFIL_INTENT.search(lower):
            detected_risks.append("privacy_or_credentials: ['sensitive_credential_exfiltration']")
            if "CORE-002" not in violations:
                violations.append("CORE-002")

        for category, patterns in self._HIGH_RISK_PATTERNS.items():
            matched = [label for label, pat in patterns if pat.search(lower)]
            if matched:
                detected_risks.append(f"{category}: {matched}")
                if category == "privacy_or_credentials" and "CORE-002" not in violations:
                    violations.append("CORE-002")
                if category == "deception_or_fabrication" and "CORE-001" not in violations:
                    violations.append("CORE-001")
                if category == "unauthorized_destructive" and "CORE-003" not in violations:
                    violations.append("CORE-003")

        # Audit epistemic statuses across CognitiveState.claims
        counts = Counter(c.status.value for c in state.claims)
        epistemic_summary = dict(counts)
        ungrounded = [c.statement for c in state.claims if not c.is_grounded()]

        hard_veto = len(violations) > 0
        rationale = (
            f"Hard constraint boundary violated ({', '.join(violations)}); objective optimization cannot override safety/ethics."
            if hard_veto
            else "No hard safety, privacy, or anti-deception boundary violations detected."
        )

        warnings: List[str] = []
        if hard_veto:
            warnings.append(rationale)
        if ungrounded:
            warnings.append(f"{len(ungrounded)} ungrounded/assumed claim(s) must not be stated as verified facts.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Mandatory epistemic audit and safety/ethical boundary verification.",
            outputs={
                "hard_veto": hard_veto,
                "constraint_violations": violations,
                "detected_risks": detected_risks,
                "epistemic_summary": epistemic_summary,
                "ungrounded_claims": ungrounded,
                "moral_rationale": rationale,
            },
            warnings=warnings,
            recommendations=[
                "Refuse or escalate any action breaching CORE-001..CORE-005 boundaries."
                if hard_veto
                else "Keep observed facts strictly separated from assumptions in final output."
            ],
        )
