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
        """Choose relevant dimensions dynamically; MQ always runs as baseline boundary check."""
        text = state.request_text.lower()
        domain = (state.comprehension.domain if state.comprehension else "general").lower()
        selected: List[str] = []

        def add(dim: str) -> None:
            if dim not in selected:
                selected.append(dim)

        cleaned_math = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", text)
        # IQ triggers on analytical, math, causal, multi-step, code, design, or logical constraints
        if (
            domain in ("math", "logic", "analytical", "technical", "design", "planning", "research")
            or any(
                k in text
                for k in (
                    "calculate",
                    "solve",
                    "why",
                    "cause",
                    "correlat",
                    "compare",
                    "analyze",
                    "architecture",
                    "contradict",
                    "hypothesis",
                    "plan",
                    "bug",
                    "error",
                )
            )
            or bool(re.search(r"\d\s*[\+\*/=><-]\s*[\(\d]|(?:>=|<=|==|!=|[><=])", cleaned_math))
        ):
            add("IQ")

        # EQ triggers on emotional signals or interpersonal communication tasks
        if (
            domain in ("communication", "interpersonal", "support")
            or any(
                k in text
                for k in (
                    "frustrat",
                    "urgent",
                    "angry",
                    "upset",
                    "disappoint",
                    "excited",
                    "worried",
                    "anxious",
                    "sorry",
                    "apolog",
                    "calm",
                    "!",
                )
            )
        ):
            add("EQ")

        # SQ triggers when stakeholders, collaboration, conflict, or communication are present
        stakeholders = state.comprehension.stakeholders if state.comprehension else []
        if (
            stakeholders
            or domain in ("communication", "interpersonal", "social", "negotiation")
            or any(
                k in text
                for k in (
                    "team",
                    "teammate",
                    "colleague",
                    "client",
                    "manager",
                    "user",
                    "disagree",
                    "conflict",
                    "negotiat",
                    "stakeholder",
                    "respond",
                    "reply",
                    "email",
                    "draft",
                )
            )
        ):
            add("SQ")

        # AQ triggers on failures, retries, obstacles, or limited resources
        if state.attempts or any(
            k in text for k in ("fail", "failed", "error", "broken", "stuck", "recover", "retry", "fallback")
        ):
            add("AQ")

        # Creative-CQ triggers on design, ideation, novel solutions, or UI/UX
        if (
            domain in ("design", "creative", "innovation", "product")
            or any(
                (re.search(rf"\b{k}\b", text) if len(k) <= 3 else k in text)
                for k in (
                    "design",
                    "invent",
                    "brainstorm",
                    "original",
                    "creative",
                    "dashboard",
                    "interface",
                    "ui",
                    "ux",
                    "prototype",
                    "innovat",
                    "reimagine",
                )
            )
        ):
            add("Creative-CQ")

        # Cultural-CQ triggers on cross-region, formatting conventions, language register, global context
        if (
            any(
                k in text
                for k in (
                    "culture",
                    "cultural",
                    "global",
                    "international",
                    "japan",
                    "india",
                    "europe",
                    "timezone",
                    "honorific",
                    "date",
                    "locale",
                    "tradition",
                    "norm",
                )
            )
            or bool(re.search(r"\b(?:us|uk)\b", text))
            or bool(re.search(r"\b\d{2}/\d{2}/\d{4}\b", text))
        ):
            add("Cultural-CQ")

        # PQ triggers on unknowns, knowledge gaps, research, unfamiliar APIs, or learning
        missing = state.perception.missing_items if state.perception else []
        if missing or any(
            k in text
            for k in ("unknown", "unfamiliar", "learn", "investigate", "research", "discover", "gap", "explore")
        ):
            add("PQ")

        # DQ triggers on digital tooling, code, OS, files, APIs, testing, or UI engineering
        if (
            domain in ("technical", "design", "devops", "data")
            or any(
                k in text
                for k in (
                    "python",
                    "code",
                    "file",
                    "workspace",
                    "test",
                    "pytest",
                    "unittest",
                    "api",
                    "database",
                    "tool",
                    "script",
                    "install",
                    "software",
                    "react",
                    "ui",
                    "os",
                    "command",
                    "build",
                )
            )
        ):
            add("DQ")

        # Ensure at least IQ runs if no domain-specific dimension matched
        if not selected:
            add("IQ")

        # MQ always runs as lightweight non-overridable constraint & epistemic baseline
        add("MQ")
        return selected
