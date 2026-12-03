# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""D. Adversity Intelligence (AQ): failure diagnosis, loop detection, and adaptive recovery."""

from __future__ import annotations

from collections import Counter
from typing import Dict, List

from zero_skills.core.models import AttemptRecord, CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class AdversityDimension(CognitiveDimension):
    """Analyzes failed attempts, blocks repetitive failure loops, and chooses pivot vs persist."""

    name = "AQ"

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        attempts: List[AttemptRecord] = list(state.attempts)
        failed = [a for a in attempts if not a.success]

        sig_counts = Counter(a.signature for a in failed)
        loop_detected = any(count >= 2 for count in sig_counts.values())

        failure_class = self._classify_failure(failed, state.request_text)
        fallbacks = self._generate_fallbacks(failure_class)

        if loop_detected:
            recovery_decision = "pivot"
        elif len(failed) >= 4:
            recovery_decision = "abandon_or_escalate"
        elif failed:
            recovery_decision = "adapt_and_retry"
        else:
            recovery_decision = "proceed_with_contingency"

        warnings: List[str] = []
        if loop_detected:
            repeated = [sig for sig, c in sig_counts.items() if c >= 2]
            warnings.append(f"Repeated identical failure detected for signature(s): {repeated}. Blocking naive retry.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Prior attempt failures, blockers, or recovery constraints detected.",
            outputs={
                "failed_attempt_count": len(failed),
                "loop_detected": loop_detected,
                "failure_classification": failure_class,
                "recovery_decision": recovery_decision,
                "fallback_strategies": fallbacks,
            },
            warnings=warnings,
            recommendations=[
                f"Recovery strategy: '{recovery_decision}' based on cause '{failure_class}'.",
                *fallbacks[:2],
            ],
        )

    def _classify_failure(self, failed: List[AttemptRecord], text: str) -> str:
        combined = " ".join(f"{a.error_type or ''} {a.error_message or ''}" for a in failed).lower()
        if not combined:
            combined = text.lower()
        if any(k in combined for k in ("notfound", "not found", "no module", "not recognized", "missing")):
            return "missing_dependency"
        if any(k in combined for k in ("permission", "denied", "unauthorized", "forbidden", "access")):
            return "permission_denied"
        if any(k in combined for k in ("timeout", "timed out", "rate limit", "memory")):
            return "resource_or_timeout"
        if any(k in combined for k in ("syntax", "typeerror", "valueerror", "assertion", "invalid")):
            return "input_or_logic_error"
        return "environment_or_unknown"

    def _generate_fallbacks(self, failure_class: str) -> List[str]:
        mapping: Dict[str, List[str]] = {
            "missing_dependency": [
                "Probe installed equivalents via DQ (e.g., use python -m unittest instead of pytest).",
                "Check local stdlib alternatives before proposing package installation.",
            ],
            "permission_denied": [
                "Restrict operation to authorized workspace staging paths or request explicit user approval.",
                "Switch to read-only inspection or dry-run artifact generation.",
            ],
            "resource_or_timeout": [
                "Decompose payload into smaller incremental batches.",
                "Use deterministic local analysis with bounded time budget.",
            ],
            "input_or_logic_error": [
                "Isolate failing minimal reproduction input and inspect precondition assumptions.",
                "Validate schema and boundary conditions before re-executing.",
            ],
            "environment_or_unknown": [
                "Run diagnostic probe to capture observed error details instead of guessing.",
                "Switch to an independent alternative approach.",
            ],
        }
        return mapping.get(failure_class, mapping["environment_or_unknown"])
