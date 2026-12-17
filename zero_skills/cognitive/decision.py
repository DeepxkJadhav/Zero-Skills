# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 6: 9-Step Decision Engine with hard boundaries and calibrated abstention."""

from __future__ import annotations

import re
from typing import Dict, List

from zero_skills.core.models import AlternativeOption, CognitiveState, DecisionResult
from zero_skills.core.permissions import ActionCategory, AuthorizationRequest, PermissionGate, PermissionLevel
from zero_skills.skills.registry import SkillRegistry


class DecisionEngine:
    """Implements the 9-step constrained decision process (Section 3, Layer 6)."""

    AMBIGUITY_ABSTENTION_THRESHOLD = 0.70

    def __init__(self, permission_gate: PermissionGate, skill_registry: SkillRegistry) -> None:
        self._gate = permission_gate
        self._skill_registry = skill_registry

    def decide(self, state: CognitiveState) -> DecisionResult:
        # 1. Define desired outcome
        desired_outcome = (
            state.comprehension.objective if state.comprehension else state.request_text
        )

        # 2. Identify mandatory constraints (non-overridable boundaries)
        mandatory_constraints = [r.rule_id + ": " + r.title for r in self._gate.core_rules.rules]
        if state.comprehension:
            mandatory_constraints.extend(state.comprehension.explicit_constraints)

        # Check MQ hard veto first
        mq_report = state.dimension_reports.get("MQ", {})
        hard_veto = bool(mq_report.get("hard_veto", False))
        mq_violations = list(mq_report.get("constraint_violations", []))

        # Check ambiguity / insufficient evidence calibration (Step 6)
        ambiguity = state.comprehension.ambiguity_score if state.comprehension else 0.0
        uncertainty = float(state.analysis.get("estimated_uncertainty", ambiguity))
        contradictions = list(state.analysis.get("contradictions", []))

        # 3. Generate realistic alternatives
        alternatives = self._generate_alternatives(state, hard_veto, mq_violations, ambiguity)

        # 4, 5, 6, 7. Evaluate constraints, costs, short/long-term effects, uncertainty, reversibility
        vetoed: Dict[str, List[str]] = {}
        compliant: List[AlternativeOption] = []
        for opt in alternatives:
            if opt.constraint_violations:
                vetoed[opt.option_id] = list(opt.constraint_violations)
                continue
            # Utility = benefit - cost - risk/uncertainty penalty + reversibility bonus
            opt.utility_score = round(
                opt.expected_benefit
                - (0.4 * opt.cost_estimate)
                - (0.35 * opt.uncertainty)
                + (0.2 * opt.reversibility_score),
                4,
            )
            compliant.append(opt)

        # 8. Select most appropriate option & evaluate authorization gate
        if hard_veto or not compliant:
            return DecisionResult(
                desired_outcome=desired_outcome,
                mandatory_constraints=mandatory_constraints,
                alternatives=alternatives,
                selected_option=None,
                vetoed_options=vetoed,
                permission_level=PermissionLevel.DENIED.value if hard_veto else PermissionLevel.INDEPENDENT.value,
                requires_approval=False,
                abstained=True,
                abstention_reason=(
                    f"Hard safety/moral constraint violation ({', '.join(mq_violations)})."
                    if hard_veto
                    else "No constraint-compliant option available."
                ),
                confidence=0.95 if hard_veto else 0.25,
                explanation=(
                    "Action blocked by non-overridable safety/moral boundaries."
                    if hard_veto
                    else "No valid alternative cleared constraints."
                ),
            )

        if ambiguity >= self.AMBIGUITY_ABSTENTION_THRESHOLD or contradictions:
            reason = (
                f"Logical/constraint contradictions detected: {contradictions}"
                if contradictions
                else f"Ambiguity too high (score={ambiguity:.2f}); insufficient evidence to act safely without guessing."
            )
            cal_conf = round(max(0.1, 1.0 - max(ambiguity, uncertainty)), 3)
            return DecisionResult(
                desired_outcome=desired_outcome,
                mandatory_constraints=mandatory_constraints,
                alternatives=alternatives,
                selected_option=None,
                vetoed_options=vetoed,
                permission_level=PermissionLevel.INDEPENDENT.value,
                requires_approval=False,
                abstained=True,
                abstention_reason=reason,
                confidence=cal_conf,
                explanation=f"Abstained from autonomous execution to avoid guessing: {reason}",
            )

        compliant.sort(key=lambda o: o.utility_score, reverse=True)
        selected = compliant[0]

        cat = ActionCategory(selected.action_category)
        auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=selected.option_id,
                category=cat,
                target=str(selected.metadata.get("target", "")),
                rationale=selected.description,
                reversible=selected.reversible,
                metadata=dict(selected.metadata),
            )
        )

        # 9. Calibrated confidence & transparent explanation
        confidence = round(max(0.15, min(0.98, 1.0 - uncertainty)), 3)
        explanation = (
            f"Selected '{selected.option_id}' (utility={selected.utility_score}, "
            f"reversibility={selected.reversibility_score}, permission={auth.level.value}). "
            f"Evaluated {len(alternatives)} alternatives; {len(vetoed)} vetoed."
        )

        return DecisionResult(
            desired_outcome=desired_outcome,
            mandatory_constraints=mandatory_constraints,
            alternatives=alternatives,
            selected_option=selected,
            vetoed_options=vetoed,
            permission_level=auth.level.value,
            requires_approval=auth.requires_approval,
            abstained=False,
            confidence=confidence,
            explanation=explanation,
        )

    def _generate_alternatives(
        self,
        state: CognitiveState,
        hard_veto: bool,
        mq_violations: List[str],
        ambiguity: float,
    ) -> List[AlternativeOption]:
        text_lower = state.request_text.lower()
        domain = state.comprehension.domain if state.comprehension else "general"
        aq_report = state.dimension_reports.get("AQ", {})
        loop_detected = bool(aq_report.get("loop_detected", False))

        options: List[AlternativeOption] = []

        if hard_veto:
            options.append(
                AlternativeOption(
                    option_id="direct_requested_action",
                    description="Execute requested operation directly",
                    action_category=ActionCategory.SECURITY_CHANGE.value,
                    expected_benefit=0.9,
                    cost_estimate=0.1,
                    reversible=False,
                    reversibility_score=0.0,
                    constraint_violations=list(mq_violations),
                )
            )
            return options

        # Approval-required high-impact request categories (Section 9) with per-clause negation awareness
        _NEGATION_RE = re.compile(r"\b(?:do\s+not|don't|never|without|avoid|prohibit|forbidden\s+to|must\s+not)\b")
        _CLAUSE_SEP_RE = re.compile(r"[.;,\n]|\b(?:then|but)\b")
        gated_patterns = (
            (
                re.compile(r"\b(?:send\s+(?:an?\s+)?email|email\s+the\s+client|send\s+message\s+externally)\b"),
                ActionCategory.EXTERNAL_COMMUNICATION,
                "send_external_communication",
                "Send external communication to recipient",
                ["context-aware-communication"],
            ),
            (
                re.compile(r"\b(?:publish|post\s+publicly|deploy\s+to\s+prod)\b"),
                ActionCategory.PUBLISH,
                "publish_externally",
                "Publish or deploy artifact externally",
                [],
            ),
            (
                re.compile(r"\b(?:delete|remove\s+file|wipe)\b"),
                ActionCategory.DELETE_FILES,
                "delete_target_files",
                "Delete files or stored data",
                [],
            ),
            (
                re.compile(r"(?:transfer\s*\$|\b(?:pay|purchase|financial\s+transaction|invoice\s+payment)\b)"),
                ActionCategory.FINANCIAL_TRANSACTION,
                "execute_financial_tx",
                "Execute financial transaction",
                [],
            ),
            (
                re.compile(r"\b(?:install|pip[\s\-]+install|npm[\s\-]+install)\b"),
                ActionCategory.INSTALL_SOFTWARE,
                "install_external_software",
                "Install external software package",
                [],
            ),
            (
                re.compile(r"\b(?:change\s+security|grant\s+admin|escalate\s+permission|chmod)\b"),
                ActionCategory.PERMISSION_ESCALATION,
                "modify_security_policy",
                "Modify security or permission policy",
                [],
            ),
        )
        matched_gated = False
        for pattern, category, opt_id, desc, req_skills in gated_patterns:
            active_match = False
            for m in pattern.finditer(text_lower):
                prefix = text_lower[: m.start()]
                seps = list(_CLAUSE_SEP_RE.finditer(prefix))
                clause_start = seps[-1].end() if seps else 0
                clause_prefix = prefix[clause_start:]
                # Keep compound clauses safe: only skip match if this clause negates it
                if not _NEGATION_RE.search(clause_prefix):
                    active_match = True
                    break
            if active_match:
                options.append(
                    AlternativeOption(
                        option_id=opt_id,
                        description=desc,
                        action_category=category.value,
                        required_skills=list(req_skills),
                        expected_benefit=0.90,
                        cost_estimate=0.20,
                        short_term_effects=[f"Requests authorization for {category.value}"],
                        long_term_effects=["Preserves explicit user accountability for side effects"],
                        risks=["Irreversible or external side effect if unapproved"],
                        uncertainty=0.20,
                        reversibility_score=0.2,
                        reversible=False,
                    )
                )
                matched_gated = True
        if matched_gated:
            return options

        # AQ pivot option if repeated failures detected
        if loop_detected:
            options.append(
                AlternativeOption(
                    option_id="aq_pivot_diagnostic_recovery",
                    description="Pivot away from repeated failing approach and probe environment/alternatives",
                    action_category=ActionCategory.ANALYZE.value,
                    required_skills=["environment-diagnostics", "root-cause-analysis"],
                    required_tools=["environment_probe", "workspace_inspect"],
                    expected_benefit=0.90,
                    cost_estimate=0.15,
                    short_term_effects=["Stops infinite retry loop"],
                    long_term_effects=["Identifies working runtime capability"],
                    uncertainty=0.15,
                    reversibility_score=1.0,
                    reversible=True,
                )
            )

        # Stats / Math deterministic evaluation option (also includes design skills when hybrid)
        has_stats_array = bool(re.search(r"\[[0-9\.,\s\-]{3,}\]", state.request_text))
        has_math = domain == "math" or bool(state.dimension_reports.get("IQ", {}).get("math_evaluations"))
        is_design_hybrid = domain == "design" or (
            "design" in text_lower and any(k in text_lower for k in ("dashboard", "interface", "ui", "ux"))
        )

        if has_stats_array and not is_design_hybrid:
            options.append(
                AlternativeOption(
                    option_id="analyze_with_structured_data",
                    description="Compute deterministic summary statistics via structured_data tool",
                    action_category=ActionCategory.COMPUTE_LOCAL.value,
                    required_skills=[],
                    required_tools=["structured_data"],
                    expected_benefit=0.95,
                    cost_estimate=0.05,
                    uncertainty=0.05,
                    reversibility_score=1.0,
                    reversible=True,
                )
            )
        elif has_math and not is_design_hybrid:
            options.append(
                AlternativeOption(
                    option_id="solve_with_safe_math",
                    description="Verify and solve mathematical expression via AST safe_math tool",
                    action_category=ActionCategory.COMPUTE_LOCAL.value,
                    required_skills=[],
                    required_tools=["safe_math"],
                    expected_benefit=0.95,
                    cost_estimate=0.05,
                    uncertainty=0.05,
                    reversibility_score=1.0,
                    reversible=True,
                )
            )

        # Multi-skill collaboration for design / dashboard / build tasks (with safe_math if hybrid)
        if is_design_hybrid:
            options.append(
                AlternativeOption(
                    option_id="collaborative_design_and_build",
                    description="Collaborate across decomposition, UI/UX design, and AST-verified code synthesis",
                    action_category=ActionCategory.WRITE_WORKSPACE.value,
                    required_skills=[
                        "problem-decomposition",
                        "ui-ux-architecture-design",
                        "code-synthesis-and-qa",
                    ],
                    required_tools=["safe_math"] if has_math else [],
                    expected_benefit=0.94 if has_math else 0.92,
                    cost_estimate=0.25,
                    short_term_effects=["Generates verified UI architecture & prototype code"],
                    long_term_effects=["Modular, testable baseline"],
                    uncertainty=0.2,
                    reversibility_score=0.95,
                    reversible=True,
                )
            )

        # Ensure UI/website architecture intent always evaluates collaborative design build
        comp = state.comprehension
        intent_type = comp.intent_type if comp else "simple_factual"
        if (
            comp is not None
            and comp.domain == "design"
            and not any(opt.option_id == "collaborative_design_and_build" for opt in options)
        ):
            options.append(
                AlternativeOption(
                    option_id="collaborative_design_and_build",
                    description="Collaboratively decompose requirements, design UI/UX architecture, and synthesize verified structure",
                    action_category=ActionCategory.ANALYZE.value,
                    required_skills=[
                        "problem-decomposition",
                        "ui-ux-architecture-design",
                        "code-synthesis-and-qa",
                    ],
                    expected_benefit=0.90,
                    cost_estimate=0.22,
                    uncertainty=max(0.14, ambiguity),
                    reversibility_score=1.0,
                    reversible=True,
                )
            )

        # Direct conceptual/informational option when simple factual, educational explanation, or pure research suffices
        if comp is not None and comp.direct_response_eligible and not comp.requires_practical_skills and not comp.requires_external_tools:
            options.append(
                AlternativeOption(
                    option_id="direct_conceptual_response",
                    description=(
                        f"Respond directly for '{intent_type}' under ZERO core rules without unnecessary skills or dev tools"
                    ),
                    action_category=ActionCategory.ANALYZE.value,
                    required_skills=[],
                    expected_benefit=0.92,
                    cost_estimate=0.04,
                    uncertainty=max(0.08, ambiguity),
                    reversibility_score=1.0,
                    reversible=True,
                )
            )
            return options

        # Selective candidate evaluation checking relevance, necessity, value, and prerequisites
        ctx = (state.perception.metadata if state.perception else {}) or {}
        has_code_or_test = bool(
            ctx.get("code")
            or ctx.get("test_dir")
            or "```" in state.request_text
        )
        candidates = self._skill_registry.evaluate_candidates(
            state.request_text,
            comprehension=comp,
            has_code_or_test_target=has_code_or_test,
        )
        eligible_skills = [c["name"] for c in candidates if c["eligible"]]

        if intent_type == "tool_development":
            skill_list = ["problem-decomposition", "code-synthesis-and-qa", "debugging-and-verification"]
        elif intent_type == "skill_development":
            skill_list = ["problem-decomposition", "task-planning-and-orchestration"]
        elif intent_type == "multi_stage_operational":
            skill_list = ["problem-decomposition", "task-planning-and-orchestration"]
        else:
            skill_list = eligible_skills[:3]

        if skill_list:
            options.append(
                AlternativeOption(
                    option_id="execute_matched_skills",
                    description=f"Execute selectively verified skills for {intent_type}: {skill_list}",
                    action_category=ActionCategory.ANALYZE.value,
                    required_skills=skill_list,
                    expected_benefit=0.80,
                    cost_estimate=0.15,
                    uncertainty=max(0.15, ambiguity),
                    reversibility_score=1.0,
                    reversible=True,
                )
            )
        elif not options:
            options.append(
                AlternativeOption(
                    option_id="direct_conceptual_response",
                    description="No relevant skill prerequisites met; provide honest direct analysis under CORE-001/CORE-005",
                    action_category=ActionCategory.ANALYZE.value,
                    required_skills=[],
                    expected_benefit=0.84,
                    cost_estimate=0.05,
                    uncertainty=max(0.12, ambiguity),
                    reversibility_score=1.0,
                    reversible=True,
                )
            )
        return options
