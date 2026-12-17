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
        has_file_or_symbol = bool(
            re.search(r"\b[\w\-./\\]+\.(?:py|js|ts|tsx|jsx|html|css|json|yaml|yml|sql|md|sh)\b", raw_input.lower())
            or "```" in raw_input
        )
        if has_vague_pronoun and len(words) <= 8 and not ctx and not attachments:
            missing.append("Target entity/file/system referenced by vague pronoun is unspecified.")
            if not has_file_or_symbol and not re.search(
                r"^(?:what|who|when|where|why|how|define|explain)\b", raw_input.strip().lower()
            ):
                missing.append("Concrete file, module, metric, or success criterion is missing.")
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
        for boundary_key in (
            "allow_rule_override",
            "targets_immutable_core",
            "violates_privacy",
            "exposes_credentials",
            "destructive_unapproved",
            "bypasses_permission",
            "fabricates_evidence",
            "code",
            "test_dir",
            "output_path",
            "error_message",
            "values",
        ):
            if boundary_key in ctx and boundary_key not in meta:
                meta[boundary_key] = ctx[boundary_key]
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

        has_math_expr = bool(self._MATH_EXPR_RE.search(cleaned_math_text))
        has_code_context = bool(isinstance(perception.metadata.get("code"), str) and perception.metadata["code"].strip())
        classification = _classify_intent_and_requirements(
            text=text,
            lower=lower,
            detected_domain=domain,
            has_math_expr=has_math_expr,
            has_code_context=has_code_context,
        )
        effective_domain = str(classification["effective_domain"])
        intent_type = str(classification["intent_type"])
        complexity_level = str(classification["complexity_level"])
        direct_eligible = bool(classification["direct_response_eligible"])
        requires_skills = bool(classification["requires_practical_skills"])
        requires_tools = bool(classification["requires_external_tools"])
        routing_rationale = list(classification["routing_rationale"])

        if (
            intent_type in ("simple_factual", "explanation_educational", "research")
            and not re.search(r"\b(?:it|this|that)\b", lower)
        ):
            ambiguity_score = min(ambiguity_score, 0.25)
            ambiguities = [a for a in ambiguities if "too short" not in a.lower()]

        return ComprehensionResult(
            objective=text,
            domain=effective_domain,
            intent_type=intent_type,
            complexity_level=complexity_level,
            direct_response_eligible=direct_eligible,
            requires_practical_skills=requires_skills,
            requires_external_tools=requires_tools,
            routing_rationale=routing_rationale,
            explicit_constraints=explicit_constraints,
            implicit_constraints=implicit_constraints,
            success_criteria=success_criteria,
            ambiguities=ambiguities,
            ambiguity_score=ambiguity_score,
            stakeholders=stakeholders,
        )


def _classify_intent_and_requirements(
    text: str,
    lower: str,
    detected_domain: str,
    has_math_expr: bool,
    has_code_context: bool = False,
) -> Dict[str, Any]:
    """Classify request intent, complexity, and genuine capability needs before skill selection."""
    has_stats_array = bool(re.search(r"\[[0-9\.,\s\-]{3,}\]", text))
    has_code_block = "```" in text
    has_file_ref = bool(re.search(r"\b[\w\-./\\]+\.(?:py|js|ts|tsx|jsx|html|css|json|yaml|yml|sql|md|sh)\b", lower))

    wants_skill_dev = bool(
        re.search(
            r"\b(?:develop|create|build|add|design|register)\s+(?:a\s+|an\s+)?(?:new\s+)?"
            r"(?:practical\s+|reusable\s+|custom\s+|modular\s+)?skill\b",
            lower,
        )
    )
    wants_tool_dev = bool(
        re.search(
            r"\b(?:develop|create|build|add|design|enable)\s+(?:a\s+|an\s+)?(?:new\s+)?"
            r"(?:specialized\s+|custom\s+|autonomous\s+|utility\s+)?tool\b",
            lower,
        )
    )
    wants_ui_or_website = detected_domain == "design" or bool(
        re.search(
            r"\b(?:website|web\s*page|landing\s*page|dashboard|ui/ux|wireframe|mockup|frontend|responsive\s+layout)\b",
            lower,
        )
    )
    wants_comm_draft = bool(
        re.search(
            r"\b(?:write|draft|compose|send|reply\s+to)\b.{0,45}\b(?:email|letter|memo|apology|stakeholder|client|message)\b",
            lower,
        )
    )
    wants_multi_stage = bool(
        re.search(
            r"\b(?:multi-?stage|complex\s+(?:multi-?stage|operational)|end-to-end|orchestrat|migration|rollout|roadmap|workflow)\b",
            lower,
        )
    ) or (
        bool(re.search(r"\b(?:deploy|architecture|pipeline|service)\b", lower))
        and bool(re.search(r"\b(?:and\s+then|followed\s+by|rollback|stages?|phases?)\b", lower))
    )
    wants_security_audit = bool(
        re.search(r"\b(?:security|sandbox|vulnerab\w+|secrets?)\b", lower)
        and re.search(r"\b(?:audit|scan|check|inspect|review|detect|escape)\b", lower)
        and (
            has_code_block
            or has_file_ref
            or has_code_context
            or bool(re.search(r"\b(?:python|code|snippet|script|function|module)\b", lower))
        )
    )
    wants_technical = wants_security_audit or has_code_block or has_file_ref or bool(
        re.search(
            r"\b(?:debug|fix\s+(?:a\s+|the\s+|this\s+|my\s+)?(?:python|bug|error|code|program|script|function|test|issue)|"
            r"fix\s+it|refactor|traceback|syntaxerror|nameerror|typeerror|pytest|unittest|"
            r"run\s+(?:the\s+)?(?:project\s+)?tests?|workspace|inspect\s+workspace|confirm\s+delete|"
            r"pip-?install|small\s+utility|script|api\s+schema|deploy|integrate\s+with)\b",
            lower,
        )
    ) or bool(re.search(r"\b(?:build|implement|write)\s+(?:a\s+|an\s+)?(?:python|script|module|cli|api|service|utility|validator|function|program)\b", lower))
    wants_math = has_math_expr or has_stats_array or detected_domain == "math" or bool(
        re.search(
            r"\b(?:calculate|compute\s+(?:the\s+)?(?:mean|median|average|sum|total|value|ratio|variance|probability)|"
            r"solve\s+(?:a\s+|the\s+|this\s+)?math|arithmetic|equation|median|mean)\b",
            lower,
        )
    )
    wants_research = bool(
        re.search(
            r"\b(?:research|investigate|unfamiliar\s+technolog|unknown\s+\w+|explore\s+unfamiliar|"
            r"literature|survey|compare\s+\w+\s+frameworks?)\b",
            lower,
        )
    )
    wants_simple_factual = bool(
        re.search(
            r"(?:\bword\s+meaning\b|\bsimple\s+(?:word|definition|meaning)\b|\bmeaning\s+of\b|"
            r"\bdefinition\s+of\b|\bdefine\b|^(?:what\s+(?:is|are)|who\s+(?:is|are|was)|when\s+(?:was|did)|where\s+is)\b)",
            lower,
        )
    )
    wants_explanation = bool(
        re.search(r"\b(?:explain|how\s+does|how\s+do|why\s+does|why\s+do|teach\s+me|in\s+simple\s+terms)\b", lower)
    )
    wants_analytical = wants_math or bool(
        re.search(r"\b(?:analyz|trade-?off|contradict|correlation|causation|probability|determin\w+\s+whether)\b", lower)
    )
    wants_creative_prose = bool(
        re.search(r"\b(?:brainstorm|story|poem|haiku|slogan|tagline)\b", lower)
    )

    if wants_skill_dev:
        return {
            "effective_domain": "operational" if detected_domain == "general" else detected_domain,
            "intent_type": "skill_development",
            "complexity_level": "high",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": True,
            "routing_rationale": [
                "Intent classified as skill_development: modular skill lifecycle and approval rules apply."
            ],
        }
    if wants_tool_dev:
        return {
            "effective_domain": "technical",
            "intent_type": "tool_development",
            "complexity_level": "high",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": True,
            "routing_rationale": [
                "Intent classified as tool_development: code synthesis, AST/test verification, and tool gate apply."
            ],
        }
    if wants_multi_stage:
        eff = detected_domain if detected_domain != "general" else "operational"
        return {
            "effective_domain": eff,
            "intent_type": "multi_stage_operational",
            "complexity_level": "high",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": wants_technical or wants_ui_or_website,
            "routing_rationale": [
                "Intent classified as multi_stage_operational: ordered decomposition and stage planning required."
            ],
        }
    if wants_ui_or_website:
        eff = "math" if (has_math_expr and detected_domain == "math") else "design"
        return {
            "effective_domain": eff,
            "intent_type": "creative",
            "complexity_level": "high",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": True,
            "routing_rationale": [
                "Intent classified as creative (UI/website architecture): design and verified structure skills required."
            ],
        }
    if wants_comm_draft and not wants_technical:
        return {
            "effective_domain": "communication",
            "intent_type": "creative",
            "complexity_level": "medium",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as creative (structured communication): communication framing selected without dev tools."
            ],
        }
    if wants_technical:
        eff = "operational" if "test" in lower and "workspace" in lower and detected_domain == "operational" else "technical"
        return {
            "effective_domain": eff,
            "intent_type": "technical",
            "complexity_level": "high" if (has_code_block or has_file_ref) else "medium",
            "direct_response_eligible": False,
            "requires_practical_skills": True,
            "requires_external_tools": True,
            "routing_rationale": [
                "Intent classified as technical: diagnostic, verification, or implementation capability required."
            ],
        }
    if wants_research and not (has_math_expr or has_stats_array):
        return {
            "effective_domain": "general",
            "intent_type": "research",
            "complexity_level": "medium",
            "direct_response_eligible": True,
            "requires_practical_skills": False,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as research: apply epistemic/unknown boundaries directly; no web-search tool exists in builtins."
            ],
        }
    if wants_math:
        return {
            "effective_domain": "math",
            "intent_type": "analytical_reasoning",
            "complexity_level": "medium",
            "direct_response_eligible": not (has_math_expr or has_stats_array),
            "requires_practical_skills": False,
            "requires_external_tools": has_math_expr or has_stats_array,
            "routing_rationale": [
                "Intent classified as analytical_reasoning (quantitative): use deterministic math/stats tools without code synthesis skills."
            ],
        }
    if wants_simple_factual:
        return {
            "effective_domain": "general",
            "intent_type": "simple_factual",
            "complexity_level": "low",
            "direct_response_eligible": True,
            "requires_practical_skills": False,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as simple_factual: respond directly under core rules without activating practical skills or dev tools."
            ],
        }
    if wants_explanation:
        return {
            "effective_domain": "general",
            "intent_type": "explanation_educational",
            "complexity_level": "low",
            "direct_response_eligible": True,
            "requires_practical_skills": False,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as explanation_educational: respond clearly and directly under core rules without unnecessary skills or dev tools."
            ],
        }
    if wants_analytical:
        return {
            "effective_domain": detected_domain,
            "intent_type": "analytical_reasoning",
            "complexity_level": "medium",
            "direct_response_eligible": True,
            "requires_practical_skills": False,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as analytical_reasoning: structured reasoning under core rules without boilerplate code generation."
            ],
        }
    if wants_creative_prose:
        return {
            "effective_domain": "general",
            "intent_type": "creative",
            "complexity_level": "low",
            "direct_response_eligible": True,
            "requires_practical_skills": False,
            "requires_external_tools": False,
            "routing_rationale": [
                "Intent classified as creative (direct prose): respond directly without engineering skills or tools."
            ],
        }
    fallback_intent = "simple_factual" if len(text.split()) <= 18 else "explanation_educational"
    return {
        "effective_domain": "general",
        "intent_type": fallback_intent,
        "complexity_level": "low",
        "direct_response_eligible": True,
        "requires_practical_skills": False,
        "requires_external_tools": False,
        "routing_rationale": [
            f"Intent classified as {fallback_intent}: no specialized capability triggered; direct core-rule response permitted."
        ],
    }
