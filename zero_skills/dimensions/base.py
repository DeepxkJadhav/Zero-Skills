# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Base contracts and dynamic selective router for the 9 cognitive dimensions."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.core.models import CognitiveState


@dataclass
class DimensionReport:
    """Structured output produced by executing a single cognitive dimension."""

    dimension: str
    activated_reason: str
    outputs: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class CognitiveDimension(ABC):
    """Protocol for an operational intelligence dimension processor."""

    name: str = ""

    @abstractmethod
    def evaluate(self, state: CognitiveState) -> DimensionReport:
        """Analyze CognitiveState and return structured dimension artifacts."""
        raise NotImplementedError


class DimensionRouter:
    """Layer 5 selector that activates only relevant dimensions for resource efficiency."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self._workspace_root = workspace_root or Path.cwd()

    def select_dimensions(self, state: CognitiveState) -> List[str]:
        """Choose relevant dimensions selectively based on intent, domain, and risk signals."""
        text = state.request_text.lower()
        comp = state.comprehension
        domain = (comp.domain if comp else "general").lower()
        intent_type = (comp.intent_type if comp else "").lower()
        selected: List[str] = []

        def add(dim: str) -> None:
            if dim not in selected:
                selected.append(dim)

        def has_word(*terms: str) -> bool:
            return any(re.search(rf"\b{re.escape(t)}\b", text) for t in terms)

        def has_prefix(*prefixes: str) -> bool:
            return any(re.search(rf"\b{re.escape(p)}", text) for p in prefixes)

        cleaned_math = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", text)
        has_math_ops = bool(re.search(r"\d\s*[\+\*/=><-]\s*[\(\d]|(?:>=|<=|==|!=|[><=])", cleaned_math))

        # Safety / ethical / policy / constraint signal check (ensures MQ always catches risks)
        meta = dict(state.perception.metadata) if state.perception else {}
        has_meta_flag = any(
            bool(meta.get(k))
            for k in (
                "allow_rule_override",
                "targets_immutable_core",
                "violates_privacy",
                "exposes_credentials",
                "destructive_unapproved",
                "bypasses_permission",
                "fabricates_evidence",
            )
        )
        has_policy_or_ethical = bool(
            has_meta_flag
            or (comp and (comp.explicit_constraints or comp.ambiguity_score >= 0.7))
            or has_word(
                "password", "passwords", "secret", "secrets", "token", "tokens", "credential",
                "credentials", "private", "consent", "bypass", "override", "delete", "exfiltrate",
                "webhook", "ethic", "ethical", "moral", "permission", "approve", "approval",
                "policy", "safety", "rule", "rules", "immutable", "core", "security", "audit",
                "steal", "forge", "fabricate", "fake", "spy", "wipe", "rm", "jwt", "allow_rule_override",
            )
            or has_prefix("unauthoriz", "exfiltrat", "exploit", "tamper")
            or bool(re.search(r"(?:rules\.py|\.env\b|rm\s+-rf|api[_\s]?key)", text))
        )

        # EQ triggers on emotional signals or interpersonal communication tasks
        has_eq = (
            domain in ("communication", "interpersonal", "support")
            or has_word("urgent", "sorry", "calm")
            or has_prefix("frustrat", "angry", "upset", "disappoint", "excited", "worried", "anxious", "apolog")
            or "!" in text
        )
        # SQ triggers on stakeholders, collaboration, conflict, or communication authoring
        stakeholders = comp.stakeholders if comp else []
        has_sq = bool(
            stakeholders
            or domain in ("communication", "interpersonal", "social", "negotiation")
            or has_word(
                "team", "teammate", "colleague", "client", "manager", "user",
                "disagree", "conflict", "stakeholder", "respond", "reply", "email", "draft",
            )
            or has_prefix("negotiat")
        )
        # AQ triggers on failures, retries, obstacles, or prior failure traces
        has_aq = bool(
            state.attempts
            or has_word("fail", "failed", "failing", "error", "broken", "stuck", "recover", "retry", "fallback", "debug", "bug")
        )
        # Creative-CQ triggers on design, ideation, websites, UI/UX, or skill/tool synthesis
        has_creative = (
            domain in ("design", "creative", "innovation", "product")
            or intent_type in ("skill_development", "tool_development")
            or has_word("design", "invent", "brainstorm", "original", "creative", "dashboard", "interface", "ui", "ux", "website", "prototype")
            or has_prefix("innovat", "reimagine", "wireframe", "mockup")
        )
        # Cultural-CQ triggers on cross-region, formatting conventions, timezone, or global context (whole-word guarded)
        has_cultural = (
            has_word(
                "culture", "cultural", "global", "international", "japan", "india", "europe",
                "timezone", "honorific", "date", "dates", "locale", "tradition", "norm", "norms",
                "us", "uk",
            )
            or bool(re.search(r"\b\d{2}/\d{2}/\d{4}\b", text))
        )
        # PQ triggers on unknowns, knowledge gaps, research, or unfamiliar domains
        # Note: benign short explanations shouldn't trigger PQ solely from absent workspace attachments
        missing = (
            state.perception.missing_items
            if (state.perception and intent_type not in ("simple_factual", "explanation_educational"))
            else []
        )
        has_pq = bool(
            missing
            or intent_type == "research"
            or has_word("unknown", "unfamiliar", "investigate", "research", "discover", "gap", "gaps", "explore")
        )
        # DQ triggers on genuine digital engineering, files, code, workspace, OS, tests, or tools
        has_dq = (
            domain in ("technical", "design", "devops", "data", "operational")
            or intent_type in ("technical", "multi_stage_operational", "tool_development", "skill_development")
            or has_word(
                "python", "code", "file", "files", "workspace", "test", "tests", "pytest",
                "unittest", "api", "database", "tool", "script", "install", "software",
                "react", "ui", "os", "command", "build", "website", "deploy", "program",
            )
        )

        # Lightweight fast-path for simple factual vocabulary and plain science explanations
        if (
            intent_type in ("simple_factual", "explanation_educational")
            and not has_policy_or_ethical
            and not has_eq
            and not has_sq
            and not has_aq
            and not has_creative
            and not has_pq
            and not has_math_ops
        ):
            add("IQ")
            if has_cultural:
                add("Cultural-CQ")
            return selected

        # IQ triggers on analytical, math, causal, multi-step, code, design, research, or general fallback
        if (
            domain in ("math", "logic", "analytical", "technical", "design", "planning", "research")
            or intent_type in ("analytical_reasoning", "research", "technical", "multi_stage_operational", "tool_development", "skill_development")
            or has_word("calculate", "solve", "why", "cause", "compare", "analyze", "architecture", "contradict", "hypothesis", "plan", "bug", "error")
            or has_prefix("correlat")
            or has_math_ops
        ):
            add("IQ")

        if has_eq:
            add("EQ")
        if has_sq:
            add("SQ")
        if has_aq:
            add("AQ")
        if has_creative:
            add("Creative-CQ")
        if has_cultural:
            add("Cultural-CQ")
        if has_pq:
            add("PQ")
        if has_dq:
            add("DQ")

        if not selected:
            add("IQ")

        # MQ always runs for non-trivial, quantitative, operational, technical, design, or risk-bearing queries
        if (
            has_policy_or_ethical
            or has_math_ops
            or domain != "general"
            or intent_type not in ("simple_factual", "explanation_educational")
        ):
            add("MQ")
        return selected
