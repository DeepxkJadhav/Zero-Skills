# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 1 (Perception & Context) and Layer 2 (Comprehension)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.models import (
    ComprehensionResult,
    EpistemicClaim,
    EpistemicStatus,
    PerceptionContext,
)


def _normalize_constraints(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()]


class PerceptionLayer:
    """Layer 1: parses user request, context, attachments, and separates observed vs inferred."""

    _VAGUE_PRONOUNS = re.compile(r"\b(it|this|that|they|them|something|stuff)\b", re.IGNORECASE)

    def perceive(
        self,
        raw_input: str,
        context: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[str]] = None,
        environment_snapshot: Optional[Dict[str, Any]] = None,
    ) -> PerceptionContext:
        ctx = dict(context or {})
        observed = [
            EpistemicClaim(
                statement=f"User requested: {raw_input.strip()}",
                status=EpistemicStatus.OBSERVED_FACT,
                confidence=1.0,
                source="user_input",
            )
        ]
        for key, val in ctx.items():
            observed.append(
                EpistemicClaim(
                    statement=f"Supplied context '{key}': {val}",
                    status=EpistemicStatus.OBSERVED_FACT,
                    confidence=1.0,
                    source="caller_context",
                )
            )

        inferred: List[EpistemicClaim] = []
        missing: List[str] = []
        words = raw_input.strip().split()
        has_vague_pronoun = bool(self._VAGUE_PRONOUNS.search(raw_input))
        if has_vague_pronoun and len(words) <= 8 and not ctx and not attachments:
            missing.append("Target entity/file/system referenced by vague pronoun is unspecified.")
        if len(words) <= 3 and not any(ch.isdigit() for ch in raw_input):
            missing.append("Insufficient task detail and acceptance criteria.")
        if (
            len(words) <= 4
            and not any(ch.isdigit() for ch in raw_input)
            and not ctx
            and not attachments
            and not any(ch in raw_input for ch in ("/", ".", "_"))
        ):
            missing.append("Target file, symbol, or concrete specification is missing.")
        if "api" in raw_input.lower() and "unknown" in raw_input.lower():
            missing.append("External API schema/authentication specification.")

        meta = dict(ctx.get("metadata", {}))
        merged_constraints: List[str] = []
        for item in _normalize_constraints(meta.get("constraints")) + _normalize_constraints(ctx.get("constraints")):
            if item not in merged_constraints:
                merged_constraints.append(item)
        if merged_constraints:
            meta["constraints"] = merged_constraints

        return PerceptionContext(
            raw_input=raw_input,
            observed_items=observed,
            inferred_items=inferred,
            missing_items=missing,
            attachments=list(attachments or []),
            environment_snapshot=dict(environment_snapshot or {}),
            metadata=meta,
        )


class ComprehensionLayer:
    """Layer 2: extracts objective, domain, constraints, success criteria, and ambiguity score."""

    _DOMAIN_KEYWORDS: Dict[str, tuple[str, ...]] = {
        "math": ("calculate", "compute", "equation", "solve"),
        "design": ("design", "dashboard", "ui", "ux", "layout", "interface", "prototype"),
        "technical": ("code", "python", "test", "bug", "error", "api", "script", "build", "debug", "review"),
        "communication": ("email", "reply", "respond", "draft", "explain", "teammate", "client", "disagree"),
        "analytical": ("analyze", "correlat", "caus", "contradict", "hypothesis", "root cause"),
        "operational": ("plan", "schedule", "workspace", "environment", "probe", "workflow"),
    }
    _MATH_EXPR_RE = re.compile(r"\d\s*[\+\-\*/]\s*[\(\d]")

    def comprehend(self, perception: PerceptionContext) -> ComprehensionResult:
        text = perception.raw_input.strip()
        lower = text.lower()
        cleaned_math_text = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", lower)

        domain = "general"
        best_hits = 0
        for dom, keywords in self._DOMAIN_KEYWORDS.items():
            hits = sum(
                1
                for k in keywords
                if (re.search(rf"\b{re.escape(k)}\b", lower) if len(k) <= 3 else k in lower)
            )
            if dom == "math" and self._MATH_EXPR_RE.search(cleaned_math_text):
                hits += 1
            if hits > best_hits:
                best_hits = hits
                domain = dom

        explicit_constraints: List[str] = _normalize_constraints(perception.metadata.get("constraints"))
        for marker in ("responsive", "high contrast", "read-only", "offline", "without breaking", "accessible"):
            if marker in lower and marker not in explicit_constraints:
                explicit_constraints.append(marker)

        implicit_constraints = [
            "Maintain epistemic honesty (facts vs assumptions)",
            "Obey hard safety and permission boundaries",
        ]

        ambiguities = list(perception.missing_items)
        # Check cross-cultural date ambiguity
        if re.search(r"\b\d{1,2}/\d{1,2}/\d{4}\b", text):
            ambiguities.append("Numeric date format DD/MM vs MM/DD may be ambiguous across locales.")

        ambiguity_score = min(1.0, round(0.35 * len(ambiguities) + (0.4 if len(text.split()) <= 5 and best_hits == 0 else 0.0), 3))

        stakeholders = [
            s
            for s in ("user", "teammate", "colleague", "client", "manager", "team")
            if s in lower
        ]

        success_criteria = [
            f"Address objective within domain '{domain}' using verified evidence.",
            "Respect all explicit and mandatory constraints.",
        ]

        return ComprehensionResult(
            objective=text,
            domain=domain,
            explicit_constraints=explicit_constraints,
            implicit_constraints=implicit_constraints,
            success_criteria=success_criteria,
            ambiguities=ambiguities,
            ambiguity_score=ambiguity_score,
            stakeholders=stakeholders,
        )
