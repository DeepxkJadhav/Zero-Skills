# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Skill Registry, discovery matching, and capability-gap detection."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from zero_skills.core.models import ComprehensionResult
from zero_skills.skills.builtins import (
    CodeSynthesisAndQASkill,
    ContextAwareCommunicationSkill,
    DebuggingVerificationSkill,
    EnvironmentDiagnosticsSkill,
    ProblemDecompositionSkill,
    RootCauseAnalysisSkill,
    SecurityAuditSkill,
    TaskPlanningSkill,
    UIUXArchitectureDesignSkill,
)
from zero_skills.skills.schema import BaseSkill


_SKILL_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "into", "what", "when",
        "where", "which", "who", "whom", "whose", "why", "how", "simple", "simply",
        "word", "words", "meaning", "mean", "define", "definition", "explain", "please",
        "can", "could", "would", "should", "will", "are", "was", "were", "have", "has",
        "had", "about", "difference", "between", "make", "give", "tell", "use", "using",
        "new", "good", "best", "human", "animal", "basic", "need", "want", "not", "just",
    }
)


def _extract_meaningful_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]{3,}", text.lower())
        if tok not in _SKILL_STOPWORDS
    }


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
            SecurityAuditSkill(),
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
        """Score and rank registered skills matching whole-word triggers and non-stopword domain tokens."""
        q_lower = query.lower()
        tokens = _extract_meaningful_tokens(q_lower)
        scored: List[Dict[str, Any]] = []
        for name, skill in self._skills.items():
            defn = skill.definition
            trigger_hits = sum(
                1
                for trig in defn.triggers
                if re.search(rf"\b{re.escape(trig.lower())}\b", q_lower)
            )
            haystack_tokens = _extract_meaningful_tokens(
                f"{name.replace('-', ' ')} {defn.purpose} {defn.description_and_activation}"
            )
            token_hits = len(tokens & haystack_tokens)
            score = (trigger_hits * 2) + token_hits
            if trigger_hits >= 1 or token_hits >= 2:
                scored.append(
                    {
                        "name": name,
                        "score": score,
                        "trigger_hits": trigger_hits,
                        "token_hits": token_hits,
                        "domain": defn.domain,
                    }
                )
        scored.sort(key=lambda item: (-item["score"], item["name"]))
        return scored

    def evaluate_candidates(
        self,
        query: str,
        comprehension: Optional[ComprehensionResult] = None,
        available_tools: Optional[List[str]] = None,
        has_code_or_test_target: bool = False,
    ) -> List[Dict[str, Any]]:
        """Evaluate skills across relevance, necessity, measurable value, and prerequisites before activation."""
        intent = comprehension.intent_type if comprehension else "simple_factual"
        direct_eligible = bool(comprehension.direct_response_eligible) if comprehension else True
        requires_skills = bool(comprehension.requires_practical_skills) if comprehension else False

        discovered = self.discover(query)
        score_map = {item["name"]: item for item in discovered}
        tools_set = set(available_tools) if available_tools is not None else None
        q_lower = query.lower()

        results: List[Dict[str, Any]] = []
        for name, skill in self._skills.items():
            defn = skill.definition
            match = score_map.get(name)
            relevant = match is not None

            # Evaluate intent-to-skill fit rather than relying on bag-of-words alone
            if intent in ("simple_factual", "explanation_educational", "research"):
                relevant = False
                required = False
                can_complete_without = True
                measurable_value = False
                reason = f"Intent '{intent}' is answerable directly under core rules without activating practical skills."
            elif intent == "analytical_reasoning" and not requires_skills:
                relevant = False
                required = False
                can_complete_without = True
                measurable_value = False
                reason = "Analytical/quantitative query uses deterministic logic or direct reasoning without code/design skills."
            else:
                if name == "context-aware-communication" and (comprehension is None or comprehension.domain != "communication"):
                    relevant = False
                if name == "code-synthesis-and-qa" and not (
                    intent in ("tool_development",)
                    or (comprehension and comprehension.domain == "design")
                    or bool(re.search(r"\b(?:implement|synthesize|generate\s+code|write\s+(?:a\s+)?(?:python|script|module|function))\b", q_lower))
                ):
                    relevant = False
                if name == "ui-ux-architecture-design" and not (comprehension and comprehension.domain == "design"):
                    relevant = False
                if name == "security-and-sandbox-audit" and not (
                    bool(re.search(r"\b(?:security|sandbox|vulnerab\w+|secrets?)\b", q_lower))
                    and bool(re.search(r"\b(?:audit|scan|check|inspect|review|detect|escape)\b", q_lower))
                ):
                    relevant = False

                required = relevant and not direct_eligible
                can_complete_without = not required
                measurable_value = required and bool(match and match["score"] >= 2)
                reason = (
                    f"Aligned with intent '{intent}' and provides structured/verified capability."
                    if measurable_value
                    else f"Skill '{name}' not justified for intent '{intent}' (score={match['score'] if match else 0})."
                )

            # Prerequisite checks (tools and target inputs)
            prereqs_ok = True
            missing_prereqs: List[str] = []
            if name == "debugging-and-verification" and not (
                has_code_or_test_target
                or bool(re.search(r"```|\.(?:py|js|ts)\b|\btest(?:s|\s+suite)\b", q_lower))
            ):
                prereqs_ok = False
                missing_prereqs.append("source_code_or_test_target")
            if tools_set is not None and name == "environment-diagnostics":
                needed = {"environment_probe", "workspace_inspect"}
                if not needed.issubset(tools_set):
                    prereqs_ok = False
                    missing_prereqs.extend(sorted(needed - tools_set))
            if name == "security-and-sandbox-audit" and not (
                has_code_or_test_target
                or bool(re.search(r"```|\.(?:py|js|ts)\b|\bdef\s+\w+\(|\bimport\s+\w+", q_lower))
            ):
                prereqs_ok = False
                missing_prereqs.append("code_payload")

            eligible = bool(relevant and required and not can_complete_without and measurable_value and prereqs_ok)
            results.append(
                {
                    "name": name,
                    "relevant": relevant,
                    "required": required,
                    "can_complete_without_skill": can_complete_without,
                    "measurable_value": measurable_value,
                    "prerequisites_satisfied": prereqs_ok,
                    "missing_prerequisites": missing_prereqs,
                    "eligible": eligible,
                    "score": match["score"] if match else 0,
                    "reason": reason,
                }
            )
        results.sort(key=lambda r: (-int(r["eligible"]), -int(r["score"]), r["name"]))
        return results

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
