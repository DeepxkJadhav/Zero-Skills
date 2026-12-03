# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Skill Registry, discovery matching, and capability-gap detection."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from zero_skills.skills.builtins import (
    CodeSynthesisAndQASkill,
    ContextAwareCommunicationSkill,
    DebuggingVerificationSkill,
    EnvironmentDiagnosticsSkill,
    ProblemDecompositionSkill,
    RootCauseAnalysisSkill,
    TaskPlanningSkill,
    UIUXArchitectureDesignSkill,
)
from zero_skills.skills.schema import BaseSkill


class SkillRegistry:
    """Validates and manages modular skills across domains with version tracking."""

    def __init__(self) -> None:
        self._skills: Dict[str, BaseSkill] = {}
        self._versions: Dict[str, Dict[int, BaseSkill]] = {}

    @classmethod
    def with_builtins(cls) -> "SkillRegistry":
        reg = cls()
        for skill in (
            ProblemDecompositionSkill(),
            RootCauseAnalysisSkill(),
            UIUXArchitectureDesignSkill(),
            CodeSynthesisAndQASkill(),
            DebuggingVerificationSkill(),
            ContextAwareCommunicationSkill(),
            TaskPlanningSkill(),
            EnvironmentDiagnosticsSkill(),
        ):
            reg.register(skill)
        return reg

    def register(self, skill: BaseSkill) -> None:
        skill.definition.validate()
        name = skill.definition.name
        ver = skill.definition.version
        self._skills[name] = skill
        self._versions.setdefault(name, {})[ver] = skill

    def rollback(self, name: str, target_version: int) -> Any:
        versions = self._versions.get(name, {})
        if target_version not in versions:
            raise ValueError(f"Version {target_version} unavailable for skill '{name}'.")
        skill = versions[target_version]
        self._skills[name] = skill
        return skill.definition

    def get(self, name: str) -> Optional[BaseSkill]:
        return self._skills.get(name)

    def list_skills(self) -> List[BaseSkill]:
        return list(self._skills.values())

    def discover(self, query: str) -> List[Dict[str, Any]]:
        """Score and rank registered skills matching query tokens and triggers."""
        q_lower = query.lower()
        tokens = {t.strip(".,;:!?") for t in q_lower.split() if len(t.strip(".,;:!?")) >= 3}
        scored: List[Dict[str, Any]] = []
        for name, skill in self._skills.items():
            defn = skill.definition
            trigger_hits = sum(1 for trig in defn.triggers if trig.lower() in q_lower)
            haystack = f"{name.replace('-', ' ')} {defn.purpose} {defn.description_and_activation}".lower()
            token_hits = sum(1 for tok in tokens if tok in haystack)
            score = (trigger_hits * 2) + token_hits
            if score > 0:
                scored.append({"name": name, "score": score, "domain": defn.domain})
        scored.sort(key=lambda item: (-item["score"], item["name"]))
        return scored

    def detect_capability_gap(self, objective: str, min_score: int = 3) -> Dict[str, Any]:
        """Step 1 of Section 6: determine whether existing skills cover the objective."""
        matches = self.discover(objective)
        top_score = matches[0]["score"] if matches else 0
        gap_detected = top_score < min_score
        return {
            "gap_detected": gap_detected,
            "top_score": top_score,
            "matching_skills": matches,
            "reason": (
                "No existing skill meets capability match threshold."
                if gap_detected
                else f"Existing skill(s) cover objective (top_score={top_score})."
            ),
        }
