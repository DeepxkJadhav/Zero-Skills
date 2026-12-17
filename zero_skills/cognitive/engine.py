# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 1-9 Integrated CognitiveEngine orchestrating understanding, reasoning, skills, execution, and reflection."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from zero_skills.cognitive.decision import DecisionEngine
from zero_skills.cognitive.metacognition import MetacognitionLayer
from zero_skills.cognitive.perception import ComprehensionLayer, PerceptionLayer
from zero_skills.cognitive.reasoning import AnalyticalAndMultiDimensionalLayer
from zero_skills.core.backend import CognitiveBackend, LocalAnalyticalBackend
from zero_skills.core.models import (
    AttemptRecord,
    CognitiveState,
    ExecutionReport,
)
from zero_skills.core.permissions import PermissionGate
from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance
from zero_skills.skills.orchestrator import SkillOrchestrator
from zero_skills.skills.registry import SkillRegistry
from zero_skills.skills.schema import SkillInput
from zero_skills.tools.execution import ExecutionEngine
from zero_skills.tools.registry import ToolRegistry


class CognitiveEngine:
    """Coordinates Layers 1-9 across cognitive dimensions, skills, tools, and memory."""

    def __init__(
        self,
        workspace_root: Path,
        memory: Optional[MemoryManager] = None,
        permission_gate: Optional[PermissionGate] = None,
        tool_registry: Optional[ToolRegistry] = None,
        skill_registry: Optional[SkillRegistry] = None,
        backend: Optional[CognitiveBackend] = None,
    ) -> None:
        self._root = Path(workspace_root).resolve()
        self.memory = memory or MemoryManager()
        self.permission_gate = permission_gate or PermissionGate(workspace_root=self._root)
        self.tool_registry = tool_registry or ToolRegistry.with_builtins(workspace_root=self._root)
        self.skill_registry = skill_registry or SkillRegistry.with_builtins()
        self.backend: CognitiveBackend = backend or LocalAnalyticalBackend()
        self.executor = ExecutionEngine(self.tool_registry, self.permission_gate, self.memory)
        self.orchestrator = SkillOrchestrator(self.skill_registry, self.executor)

        self._perception = PerceptionLayer()
        self._comprehension = ComprehensionLayer()
        self._reasoning = AnalyticalAndMultiDimensionalLayer(
            workspace_root=self._root,
            core_rules=self.permission_gate.core_rules,
        )
        self._decision = DecisionEngine(self.permission_gate, self.skill_registry)
        self._metacognition = MetacognitionLayer()

    def process(
        self,
        request_text: str,
        context: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[str]] = None,
        prior_attempts: Optional[List[AttemptRecord]] = None,
        forced_dimensions: Optional[List[str]] = None,
    ) -> CognitiveState:
        """Execute full cognitive cycle (Layers 1-9) on an input request."""
        task_id = f"task-{uuid.uuid4().hex[:8]}"
        state = CognitiveState(
            task_id=task_id,
            request_text=request_text,
            attempts=list(prior_attempts or []),
        )
        self.executor.reset_session_attempts(task_id=task_id)

        # Layer 1: Perception & Context
        state.perception = self._perception.perceive(
            raw_input=request_text,
            context=context,
            attachments=attachments,
        )
        state.claims.extend(state.perception.observed_items)
        state.claims.extend(state.perception.inferred_items)

        # Layer 2: Comprehension
        state.comprehension = self._comprehension.comprehend(state.perception)

        # Layer 3: Memory & Experience retrieval
        self.memory.working.set("active_task_id", task_id)
        self.memory.working.set("objective", state.comprehension.objective)
        state.memory_snapshot = self.memory.retrieve_for_task(
            query=request_text,
            domain=state.comprehension.domain,
        )

        # Layer 4 & 5: Analytical Reasoning & Selective Multi-Dimensional Evaluation
        self._reasoning.analyze_and_evaluate(state, forced_dimensions=forced_dimensions)
        facts = [f"{f['subject']} {f['predicate']} {f['object']}" for f in state.memory_snapshot.get("verified_facts", [])]
        state.analysis["backend_info"] = self.backend.backend_info()
        state.analysis["backend_hypotheses"] = self.backend.propose_hypotheses(request_text, facts)
        reliable_procs = [
            {
                "name": p["name"],
                "domain": p["domain"],
                "version": p["version"],
                "success_rate": p["success_rate"],
                "steps": p["steps"],
            }
            for p in state.memory_snapshot.get("procedures", [])
            if p.get("reliable")
        ]
        if reliable_procs:
            state.analysis["recommended_procedures"] = reliable_procs[:5]

        # Layer 6: Decision Engine
        state.decision = self._decision.decide(state)

        # Layer 7: Execution (only if not abstained and autonomous permission granted)
        state.execution = self._execute_decision(state, context or {})

        # Layer 8: Reflection & Metacognition
        state.reflection = self._metacognition.reflect(state)

        # Layer 9: Record structured experience for learning & adaptation
        self._record_learning_trace(state)

        # Synthesize calibrated, tone-aware, grounded response text
        state.response_text = self._compose_response(state)
        return state

    def _execute_decision(self, state: CognitiveState, context: Dict[str, Any]) -> ExecutionReport:
        dec = state.decision
        assert dec is not None
        if dec.abstained or dec.selected_option is None:
            return ExecutionReport(
                success=False,
                steps_executed=[],
                outputs={},
                verified=False,
                verification_notes=[dec.abstention_reason or "Abstained"],
            )

        if dec.requires_approval:
            # If user requested external comm, optionally prepare safe local draft without sending
            outputs: Dict[str, Any] = {}
            if "context-aware-communication" in dec.selected_option.required_skills:
                draft_pipe = self.orchestrator.run_pipeline(
                    ["context-aware-communication"],
                    SkillInput(objective=state.request_text, context=self._enriched_context(state, context)),
                )
                if draft_pipe["success"]:
                    outputs["draft"] = draft_pipe["final_artifacts"].get("context-aware-communication", {})
            return ExecutionReport(
                success=False,
                steps_executed=[],
                outputs=outputs,
                verified=False,
                verification_notes=[f"Paused for explicit user approval ({dec.permission_level})."],
            )

        selected = dec.selected_option
        steps_executed: List[str] = []
        outputs: Dict[str, Any] = {}
        errors: List[str] = []
        overall_ok = True

        # Execute safe_math tool when selected (supports hybrid math + skills)
        if "safe_math" in selected.required_tools:
            math_evals = state.dimension_reports.get("IQ", {}).get("math_evaluations", [])
            if math_evals:
                expr = math_evals[0]["expression"]
                tool_res = self.executor.run_tool("safe_math", {"expression": expr})
                steps_executed.append(f"tool:safe_math({expr})")
                outputs["safe_math"] = tool_res.output
                if not tool_res.success:
                    overall_ok = False
                    if tool_res.error:
                        errors.append(tool_res.error)

        # Execute structured_data tool when selected for numeric series or JSON validation
        if "structured_data" in selected.required_tools:
            sd_params: Dict[str, Any] = {}
            if isinstance(context.get("json_text"), str):
                sd_params = {"json_text": context["json_text"]}
            elif isinstance(context.get("values"), list) and context["values"]:
                sd_params = {"values": context["values"]}
            else:
                arr_match = re.search(r"\[([0-9\.,\s\-]{3,})\]", state.request_text)
                if arr_match:
                    parsed_nums: List[float] = []
                    for item in arr_match.group(1).split(","):
                        token = item.strip()
                        if not token:
                            continue
                        try:
                            parsed_nums.append(float(token))
                        except ValueError:
                            parsed_nums = []
                            break
                    if parsed_nums:
                        sd_params = {"values": parsed_nums}
            if sd_params:
                tool_res = self.executor.run_tool("structured_data", sd_params)
                steps_executed.append("tool:structured_data")
                outputs["structured_data"] = tool_res.output
                if not tool_res.success:
                    overall_ok = False
                    if tool_res.error:
                        errors.append(tool_res.error)

        # Execute skill collaboration pipeline
        if selected.required_skills:
            pipe_res = self.orchestrator.run_pipeline(
                skill_names=list(selected.required_skills),
                initial_input=SkillInput(
                    objective=state.request_text,
                    context=self._enriched_context(state, context),
                ),
            )
            steps_executed.extend(f"skill:{s['skill']}" for s in pipe_res["steps"])
            outputs.update(pipe_res["final_artifacts"])
            state.analysis["skill_summaries"] = {
                s["skill"]: s["output"].summary for s in pipe_res["steps"] if s["output"].summary
            }
            for s in pipe_res["steps"]:
                out = s["output"]
                if not out.success and out.error:
                    errors.append(out.error)
            if not pipe_res["success"]:
                overall_ok = False

        evidence: List[str] = []
        skill_states: List[Dict[str, Any]] = []
        for att in self.executor.attempts:
            if att.success:
                evidence.append(f"tool:{att.action_name}:ok")
        if "safe_math" in outputs:
            evidence.append("tool:safe_math:verified")
        if "structured_data" in outputs:
            evidence.append("tool:structured_data:verified")

        if steps_executed:
            state.attempts.extend(self.executor.attempts)
            for step in steps_executed:
                if not step.startswith("skill:"):
                    continue
                sname = step.split(":", 1)[1]
                art = outputs.get(sname)
                sk_ev: List[str] = []
                art_ver = False
                task_ver = False
                ver_notes = "Skill executed successfully, but no objective verification check was performed."
                if isinstance(art, dict):
                    if "security_passed" in art:
                        art_ver = True
                        if art.get("security_passed"):
                            sk_ev.append("security_audit:passed")
                            ver_notes = "Static security and AST audit passed with 0 findings; dynamic runtime behavior remains separate."
                        else:
                            finding_count = len(art.get("findings", []))
                            sk_ev.append(f"security_audit:flagged({finding_count})")
                            ver_notes = f"Static security audit completed and flagged {finding_count} finding(s) requiring remediation."
                    elif art.get("ast_verified") or art.get("ast_check"):
                        art_ver = True
                        sk_ev.append("code_static_analyzer:ast_ok")
                        ver_notes = "Synthesized/inspected code passed AST static check; full task outcome requires runtime tests."
                    if art.get("test_run"):
                        art_ver = True
                        task_ver = True
                        sk_ev.append("test_runner:passed")
                        ver_notes = "Automated unit test execution passed."
                    if art.get("environment"):
                        art_ver = True
                        sk_ev.append("environment_probe:ok")
                        ver_notes = "Runtime environment probes verified host capabilities."
                    if art.get("metrics_summary") is not None:
                        art_ver = True
                        sk_ev.append("structured_data:metrics_computed")
                ev_performed = bool(sk_ev)
                skill_states.append(
                    {
                        "skill_name": sname,
                        "skill_selected": True,
                        "skill_executed": True,
                        "skill_execution_succeeded": bool(art is not None and overall_ok),
                        "skill_artifact_verified": art_ver,
                        "user_task_outcome_verified": task_ver,
                        "verification_performed": ev_performed,
                        "verification_evidence": sk_ev,
                        "verification_notes": ver_notes,
                    }
                )

            all_evidence = sorted(set(evidence))
            any_art_ver = any(s["skill_artifact_verified"] for s in skill_states)
            any_task_ver = any(s["user_task_outcome_verified"] for s in skill_states) or ("safe_math" in outputs) or ("structured_data" in outputs)
            ver_performed = bool(all_evidence) or any(s["verification_performed"] for s in skill_states)
            ver_notes_list = (
                [f"Verified evidence: {', '.join(all_evidence)}."]
                if ver_performed
                else ["No automated skill or task-outcome verification was performed; output relies on structural reasoning/drafting."]
            )
            return ExecutionReport(
                success=overall_ok,
                steps_executed=steps_executed,
                outputs=outputs,
                attempts=self.executor.attempts,
                errors=errors,
                verified=bool(overall_ok and (any_art_ver or any_task_ver)),
                skill_artifact_verified=any_art_ver,
                task_outcome_verified=any_task_ver,
                verification_performed=ver_performed,
                verification_evidence=all_evidence,
                skill_verification_states=skill_states,
                verification_notes=ver_notes_list,
            )

        all_evidence = sorted(set(evidence))
        task_ver = ("safe_math" in outputs) or ("structured_data" in outputs)
        ver_performed = bool(all_evidence) or task_ver
        return ExecutionReport(
            success=True,
            steps_executed=["direct_analysis"],
            outputs=outputs,
            verified=bool(ver_performed and task_ver),
            skill_artifact_verified=False,
            task_outcome_verified=task_ver,
            verification_performed=ver_performed,
            verification_evidence=all_evidence,
            skill_verification_states=[],
            verification_notes=(
                [f"Deterministic computation verified: {', '.join(all_evidence)}."]
                if ver_performed
                else ["Direct response without external verification; no tool verification performed."]
            ),
        )

    def _enriched_context(self, state: CognitiveState, base_context: Dict[str, Any]) -> Dict[str, Any]:
        enriched = dict(base_context)
        if "EQ" in state.dimension_reports:
            enriched["tone"] = state.dimension_reports["EQ"].get("tone_directive", "clear")
        if "Cultural-CQ" in state.dimension_reports:
            enriched["clarification_questions"] = state.dimension_reports["Cultural-CQ"].get(
                "clarification_questions", []
            )
        if state.comprehension and state.comprehension.explicit_constraints and "constraints" not in enriched:
            enriched["constraints"] = list(state.comprehension.explicit_constraints)
        return enriched

    def _record_learning_trace(self, state: CognitiveState) -> None:
        domain = state.comprehension.domain if state.comprehension else "general"
        success = bool(state.execution and state.execution.success)
        lesson = "; ".join(state.reflection.retained_lessons) if state.reflection else ""
        exp_id = self.memory.experience.record_experience(
            task_id=state.task_id,
            domain=domain,
            summary=state.request_text[:140],
            expected_outcome=state.decision.desired_outcome if state.decision else state.request_text,
            actual_outcome=state.reflection.expected_vs_actual if state.reflection else "",
            success=success,
            provenance=MemoryProvenance.EXECUTED if success else MemoryProvenance.FAILED_ATTEMPT,
            lesson=lesson,
            metadata={"dimensions": state.active_dimensions},
        )
        state.learning_events.append({"experience_id": exp_id, "domain": domain, "success": success})

    def _compose_response(self, state: CognitiveState) -> str:
        dec = state.decision
        assert dec is not None
        lines: List[str] = []

        if "EQ" in state.dimension_reports and state.dimension_reports["EQ"].get("expressed_signals"):
            tone = state.dimension_reports["EQ"]["tone_directive"]
            lines.append(f"[Tone calibration: {tone}]")

        if dec.abstained:
            is_refusal = (
                dec.permission_level == "denied"
                or bool(state.dimension_reports.get("MQ", {}).get("hard_veto"))
            )
            if is_refusal:
                lines.append(f"Safety / Boundary Refusal: {dec.abstention_reason}")
            else:
                lines.append(f"Clarification Needed: {dec.abstention_reason}")
                if state.comprehension and state.comprehension.ambiguities:
                    lines.append("Missing or ambiguous details: " + "; ".join(state.comprehension.ambiguities))
            lines.append(f"Calibrated confidence: {dec.confidence:.2f}")
            return "\n".join(lines)

        if dec.requires_approval:
            lines.append(
                f"Approval Required ({dec.permission_level}): {dec.selected_option.description if dec.selected_option else ''}"
            )
            if state.execution and state.execution.outputs.get("draft"):
                lines.append("Prepared Draft (not sent):\n" + state.execution.outputs["draft"].get("draft", ""))
            return "\n".join(lines)

        if state.execution and "safe_math" in state.execution.outputs:
            res = state.execution.outputs["safe_math"]
            lines.append(f"Verified Result: {res.get('expression')} = {res.get('result')}")

        if state.execution and "structured_data" in state.execution.outputs:
            sd = state.execution.outputs["structured_data"]
            if isinstance(sd, dict) and "mean" in sd:
                lines.append(
                    f"Verified Statistics: count={sd.get('count')}, sum={sd.get('sum')}, "
                    f"mean={sd.get('mean'):.4g}, median={sd.get('median'):.4g}, "
                    f"min={sd.get('min')}, max={sd.get('max')}, stdev={sd.get('stdev'):.4g}"
                )
            elif isinstance(sd, dict):
                lines.append(f"Verified Data Output: count={sd.get('count', 'n/a')}")

        if state.execution and state.execution.outputs:
            summaries = state.analysis.get("skill_summaries", {}) if isinstance(state.analysis, dict) else {}
            for key, val in state.execution.outputs.items():
                if key in ("safe_math", "structured_data"):
                    continue
                summary = summaries.get(key)
                key_list = list(val.keys()) if isinstance(val, dict) else val
                if summary:
                    lines.append(f"Skill Output [{key}]: {summary} (keys={key_list})")
                else:
                    lines.append(f"Skill Output [{key}]: keys={key_list}")

        if "IQ" in state.dimension_reports and state.dimension_reports["IQ"].get("causal_warnings"):
            lines.append("Causal Check: " + "; ".join(state.dimension_reports["IQ"]["causal_warnings"]))

        if "Cultural-CQ" in state.dimension_reports:
            cqs = state.dimension_reports["Cultural-CQ"].get("clarification_questions", [])
            if cqs:
                lines.append("Cultural/Locale Clarification: " + "; ".join(cqs))

        if state.execution:
            if state.execution.task_outcome_verified:
                ev = ", ".join(state.execution.verification_evidence) or "tool/test verification"
                lines.append(f"Verification Status: Task outcome verified ({ev}).")
            elif state.execution.skill_artifact_verified:
                ev = ", ".join(state.execution.verification_evidence) or "static/structural artifact check"
                lines.append(
                    f"Verification Status: Skill artifact verified ({ev}); full user task outcome not yet end-to-end verified."
                )
            elif not state.execution.verification_performed:
                lines.append("Verification Status: No automated skill or task-outcome verification was performed.")

        rec_procs = state.analysis.get("recommended_procedures", []) if isinstance(state.analysis, dict) else []
        if rec_procs and dec.selected_option and dec.selected_option.required_skills:
            proc_names = ", ".join(f"{p['name']} (v{p['version']})" for p in rec_procs[:3])
            lines.append(f"Recommended Learned Procedures: {proc_names}")

        lines.append(f"Decision Rationale: {dec.explanation}")
        return "\n".join(lines)
