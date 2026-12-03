# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Evidence-based LearningEvaluator preventing premature promotion and regressions."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class LearningEvaluator:
    """Evaluates multi-trial statistical reliability and A/B baseline-vs-candidate deltas."""

    MIN_TRIALS_FOR_RELIABILITY = 3
    MIN_SUCCESS_RATE = 0.75

    def evaluate_procedure(self, procedure_record: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if procedure_record is None:
            return {"reliable": False, "reason": "Procedure not found", "trials": 0, "success_rate": 0.0}
        s_count = int(procedure_record.get("success_count", 0))
        f_count = int(procedure_record.get("failure_count", 0))
        total = s_count + f_count
        rate = (s_count / total) if total > 0 else 0.0
        reliable = s_count >= self.MIN_TRIALS_FOR_RELIABILITY and rate >= self.MIN_SUCCESS_RATE
        reason = (
            "Meets multi-trial reliability threshold."
            if reliable
            else f"Insufficient evidence (successes={s_count}/{total}, threshold>={self.MIN_TRIALS_FOR_RELIABILITY} at {self.MIN_SUCCESS_RATE:.0%})."
        )
        return {
            "name": procedure_record["name"],
            "trials": total,
            "success_count": s_count,
            "success_rate": round(rate, 4),
            "reliable": reliable,
            "reason": reason,
        }

    def compare_baseline_vs_candidate(
        self,
        baseline_outcomes: List[bool],
        candidate_outcomes: List[bool],
    ) -> Dict[str, Any]:
        if not baseline_outcomes or len(baseline_outcomes) != len(candidate_outcomes):
            raise ValueError("Baseline and candidate outcomes must be non-empty lists of equal length.")

        n = len(baseline_outcomes)
        base_rate = sum(1 for x in baseline_outcomes if x) / n
        cand_rate = sum(1 for x in candidate_outcomes if x) / n
        regressions = sum(1 for b, c in zip(baseline_outcomes, candidate_outcomes) if b and not c)
        regression_rate = regressions / n
        delta = cand_rate - base_rate
        approved = regression_rate == 0.0 and delta > 0.0

        return {
            "approved": approved,
            "baseline_rate": round(base_rate, 4),
            "candidate_rate": round(cand_rate, 4),
            "improvement_delta": round(delta, 4),
            "regressions": regressions,
            "regression_rate": round(regression_rate, 4),
            "reason": (
                "Candidate improves performance with zero regressions."
                if approved
                else f"Rejected: regression_rate={regression_rate:.2f}, improvement_delta={delta:.2f}."
            ),
        }
