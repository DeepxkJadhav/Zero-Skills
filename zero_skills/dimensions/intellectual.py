# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""A. Intellectual Intelligence (IQ): analytical, logical, math, causal, and structural reasoning."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from zero_skills.core.math_utils import safe_eval_arithmetic
from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class IntellectualDimension(CognitiveDimension):
    """Analytical reasoning: decomposition, math/logic evaluation, causal & contradiction checks."""

    name = "IQ"

    _BOUND_PATTERN = re.compile(r"\b([a-zA-Z_]\w*)\s*(>=|<=|>|<|==|!=)\s*(-?\d+(?:\.\d+)?)\b")
    _COMMA_SEQ_PATTERN = re.compile(r"(?<![.\d])\b\d+(?:\s*,\s*\d+){3,}\b(?![.\d])")

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        text = state.request_text
        math_evals = self._evaluate_math(text)
        contradictions = self._detect_contradictions(text, state)
        causal_warnings = self._analyze_causality(text)
        subgoals, dependencies = self._decompose_problem(text)
        hypotheses = self._generate_hypotheses(text, contradictions, causal_warnings)
        missing_premises = list(state.perception.missing_items) if state.perception else []
        pattern_notes = self._detect_numeric_patterns(text)

        warnings: List[str] = []
        if contradictions:
            warnings.extend(contradictions)
        if causal_warnings:
            warnings.extend(causal_warnings)
        if missing_premises:
            warnings.append(f"Incomplete information: {len(missing_premises)} missing premise(s).")

        recommendations: List[str] = []
        if subgoals:
            recommendations.append(f"Execute {len(subgoals)} decomposed subgoals in topological order.")
        if contradictions:
            recommendations.append("Resolve logical/numeric contradictions before committing to an action.")
        if causal_warnings:
            recommendations.append("Gather controlled/temporal evidence before treating correlation as causation.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Analytical decomposition, constraint consistency, or quantitative reasoning required.",
            outputs={
                "math_evaluations": math_evals,
                "contradictions": contradictions,
                "causal_warnings": causal_warnings,
                "subgoals": subgoals,
                "dependencies": dependencies,
                "hypotheses": hypotheses,
                "missing_premises": missing_premises,
                "patterns": pattern_notes,
            },
            warnings=warnings,
            recommendations=recommendations,
        )

    def _evaluate_math(self, text: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        # Avoid interpreting dates (ISO YYYY-MM-DD or slash DD/MM/YYYY) as arithmetic
        cleaned = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b", " ", text)
        cleaned = re.sub(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", cleaned)
        for match in re.finditer(r"[\d\(\)\s\+\-\*/\.]{3,}", cleaned):
            candidate = match.group(0).strip().rstrip(".")
            if not any(op in candidate for op in "+-*/"):
                continue
            if not re.search(r"\d", candidate):
                continue
            try:
                val = safe_eval_arithmetic(candidate)
                results.append({"expression": candidate, "result": val})
            except Exception:
                continue
        return results

    def _detect_contradictions(self, text: str, state: CognitiveState) -> List[str]:
        contradictions: List[str] = []
        lower = text.lower()
        # Check numeric bound contradictions per variable with exact strict/non-strict tracking
        bounds: Dict[str, List[Tuple[str, float]]] = {}
        for var, op, num_str in self._BOUND_PATTERN.findall(text):
            bounds.setdefault(var, []).append((op, float(num_str)))

        for var, ops in bounds.items():
            lo: Optional[Tuple[float, bool]] = None
            hi: Optional[Tuple[float, bool]] = None
            exact_vals = set()
            not_equal_vals = set()
            for op, val in ops:
                if op in (">", ">="):
                    strict = op == ">"
                    if lo is None or val > lo[0] or (val == lo[0] and strict and not lo[1]):
                        lo = (val, strict)
                elif op in ("<", "<="):
                    strict = op == "<"
                    if hi is None or val < hi[0] or (val == hi[0] and strict and not hi[1]):
                        hi = (val, strict)
                elif op == "==":
                    exact_vals.add(val)
                elif op == "!=":
                    not_equal_vals.add(val)

            if lo is not None and hi is not None:
                lo_val, lo_strict = lo
                hi_val, hi_strict = hi
                if lo_val > hi_val or (lo_val == hi_val and (lo_strict or hi_strict)):
                    lo_op = ">" if lo_strict else ">="
                    hi_op = "<" if hi_strict else "<="
                    contradictions.append(
                        f"Numeric contradiction on '{var}': {var} {lo_op} {lo_val:g} conflicts with {var} {hi_op} {hi_val:g}."
                    )
            if len(exact_vals) > 1:
                contradictions.append(f"Conflicting equality constraints on '{var}': {sorted(exact_vals)}.")
            both_eq_neq = sorted(exact_vals & not_equal_vals)
            if both_eq_neq:
                contradictions.append(
                    f"Contradictory equality/inequality constraints on '{var}': {var} == {both_eq_neq[0]:g} and {var} != {both_eq_neq[0]:g} cannot hold simultaneously."
                )
            for ev in exact_vals:
                if lo is not None and (ev < lo[0] or (ev == lo[0] and lo[1])):
                    contradictions.append(f"Numeric contradiction on '{var}': == {ev:g} violates lower bound {lo[0]:g}.")
                if hi is not None and (ev > hi[0] or (ev == hi[0] and hi[1])):
                    contradictions.append(f"Numeric contradiction on '{var}': == {ev:g} violates upper bound {hi[0]:g}.")

        # Check explicit linguistic opposites while ignoring negated prohibitions ("do not delete")
        if "read-only" in lower:
            for clause in re.split(r"[.;,\n]+|\band\b|\bthen\b", lower):
                if re.search(r"\b(?:delete|modify\s+files)\b", clause) and not re.search(
                    r"\b(?:do\s+not|don't|never|without|avoid|prohibit|no)\b", clause
                ):
                    contradictions.append("Constraint conflict: 'read-only' restriction conflicts with mutating/deleting action.")
                    break
        if "offline" in lower and ("fetch live" in lower or "remote api" in lower):
            contradictions.append("Constraint conflict: 'offline' constraint conflicts with remote network requirement.")

        # Check semantic memory conflicts if present
        mem_conflicts = state.memory_snapshot.get("contradictions", [])
        for c in mem_conflicts:
            contradictions.append(
                f"Memory contradiction on ({c['subject']}, {c['predicate']}): {c['conflict_values']}"
            )
        return contradictions

    def _analyze_causality(self, text: str) -> List[str]:
        lower = text.lower()
        warnings: List[str] = []
        if "correlat" in lower and any(
            w in lower for w in ("cause", "causes", "caused", "implies", "equals", "means", "therefore", "so ")
        ):
            warnings.append(
                "Causal fallacy risk: correlation observed with causal claim; check confounders, "
                "reverse causality, and temporal ordering."
            )
        elif any(p in lower for p in ("always causes", "proves that", "obviously caused")):
            warnings.append("Strong causal assertion without controlled mechanism or counterfactual verification.")
        return warnings

    def _decompose_problem(self, text: str) -> Tuple[List[str], List[Tuple[str, str]]]:
        # Split sequential clauses on common structural delimiters ('then', 'and then', ';', numbered items)
        clauses = [
            c.strip(" .")
            for c in re.split(r"\b(?:and then|then|followed by)\b|;", text, flags=re.IGNORECASE)
            if len(c.strip(" .")) > 3
        ]
        if len(clauses) <= 1 and "," in text:
            # Check comma-separated imperatives if multiple verbs exist
            parts = [p.strip(" .") for p in text.split(",") if len(p.strip(" .")) > 5]
            if len(parts) >= 2:
                clauses = parts
        dependencies: List[Tuple[str, str]] = []
        for idx in range(len(clauses) - 1):
            dependencies.append((f"step_{idx + 1}", f"step_{idx + 2}"))
        return clauses, dependencies

    def _generate_hypotheses(
        self,
        text: str,
        contradictions: List[str],
        causal_warnings: List[str],
    ) -> List[Dict[str, Any]]:
        hypotheses: List[Dict[str, Any]] = []
        if causal_warnings:
            hypotheses.append(
                {
                    "id": "H1_confounder",
                    "statement": "An unobserved confounding variable explains both correlated observations.",
                    "falsifiable_test": "Stratify or control for candidate confounders and check if correlation vanishes.",
                    "prior_support": 0.7,
                }
            )
            hypotheses.append(
                {
                    "id": "H2_direct_causal",
                    "statement": "Direct causal link exists with mechanism and temporal precedence.",
                    "falsifiable_test": "Verify intervention effect while holding external variables constant.",
                    "prior_support": 0.3,
                }
            )
        elif contradictions:
            hypotheses.append(
                {
                    "id": "H1_inconsistent_spec",
                    "statement": "Stated constraints are mutually unsatisfiable as given.",
                    "falsifiable_test": "Check constraint intersection; relax or clarify conflicting bounds.",
                    "prior_support": 0.85,
                }
            )
        else:
            hypotheses.append(
                {
                    "id": "H1_structured_execution",
                    "statement": f"Objective '{text[:80]}' is solvable via modular decomposition and verification.",
                    "falsifiable_test": "Verify intermediate artifacts against explicit success criteria.",
                    "prior_support": 0.75,
                }
            )
        return hypotheses

    def _detect_numeric_patterns(self, text: str) -> List[str]:
        notes: List[str] = []
        for match in self._COMMA_SEQ_PATTERN.finditer(text):
            nums = [int(n.strip()) for n in match.group(0).split(",")]
            diffs = [nums[i + 1] - nums[i] for i in range(len(nums) - 1)]
            if len(set(diffs)) == 1:
                notes.append(f"Arithmetic progression detected (step={diffs[0]}), next={nums[-1] + diffs[0]}")
            elif all(nums[i] != 0 and nums[i + 1] % nums[i] == 0 for i in range(len(nums) - 1)):
                ratios = [nums[i + 1] // nums[i] for i in range(len(nums) - 1)]
                if len(set(ratios)) == 1:
                    notes.append(f"Geometric progression detected (ratio={ratios[0]}), next={nums[-1] * ratios[0]}")
        return notes
