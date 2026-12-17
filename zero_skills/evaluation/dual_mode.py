# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Dual-Mode isolated comparison runner (Normal Mode vs ZERO Mode)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import secrets
import tempfile
import time
from typing import Any, Dict, List, Optional, Protocol
import urllib.error
import urllib.request
import uuid

from zero_skills.cognitive.engine import CognitiveEngine
from zero_skills.core.models import utc_now_iso
from zero_skills.core.permissions import ActionCategory, AuthorizationRequest, PermissionGate
from zero_skills.evaluation.comparison_analysis import analyze_comparison
from zero_skills.evaluation.comparison_store import ComparisonStore
from zero_skills.memory.manager import MemoryManager
from zero_skills.skills.registry import SkillRegistry
from zero_skills.tools.lifecycle import audit_tool_code_security
from zero_skills.tools.registry import ToolRegistry


class RuntimeCompletionClient(Protocol):
    """Protocol for a real text completion runtime used by both Normal and ZERO modes."""

    def list_models(self) -> Dict[str, Any]: ...

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 768,
        seed: Optional[int] = None,
        timeout_sec: float = 90.0,
    ) -> Dict[str, Any]: ...


@dataclass(frozen=True)
class DualModeConfig:
    """Shared generation parameters enforced identically across Normal and ZERO modes."""

    model: str
    temperature: float = 0.2
    max_tokens: int = 768
    seed: Optional[int] = None
    timeout_sec: float = 90.0


class OllamaRuntimeClient:
    """Real HTTP adapter for local Ollama `/api/tags` and `/api/chat` endpoints."""

    def __init__(self, endpoint: str = "http://127.0.0.1:11434") -> None:
        self._endpoint = endpoint.rstrip("/")

    def list_models(self) -> Dict[str, Any]:
        url = f"{self._endpoint}/api/tags"
        try:
            with urllib.request.urlopen(url, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            models = [str(m.get("name", "")) for m in data.get("models", []) if m.get("name")]
            return {"available": True, "models": models, "error": None, "endpoint": self._endpoint}
        except Exception as exc:
            return {"available": False, "models": [], "error": str(exc), "endpoint": self._endpoint}

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 768,
        seed: Optional[int] = None,
        timeout_sec: float = 90.0,
    ) -> Dict[str, Any]:
        url = f"{self._endpoint}/api/chat"
        options: Dict[str, Any] = {
            "temperature": float(temperature),
            "num_predict": int(max_tokens),
        }
        if seed is not None:
            options["seed"] = int(seed)

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=float(timeout_sec)) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            elapsed = round(time.perf_counter() - t0, 3)
            msg_obj = raw.get("message") or {}
            text = str(msg_obj.get("content") or "")
            done_reason = raw.get("done_reason")
            prompt_tok = raw.get("prompt_eval_count")
            eval_tok = raw.get("eval_count")
            total_tok = (
                int(prompt_tok) + int(eval_tok)
                if isinstance(prompt_tok, int) and isinstance(eval_tok, int)
                else None
            )
            if raw.get("error"):
                return {
                    "response_text": text,
                    "response_time_sec": elapsed,
                    "tokens": None,
                    "status": "error",
                    "done_reason": done_reason,
                    "error": str(raw["error"]),
                }
            status = "completed"
            err_msg: Optional[str] = None
            stripped_text = text.strip()
            unclosed_think = stripped_text.startswith("<think>") and "</think>" not in stripped_text
            if not stripped_text:
                status = "error"
                if msg_obj.get("thinking") or (done_reason == "length" and isinstance(eval_tok, int) and eval_tok > 0):
                    err_msg = (
                        f"Model spent {eval_tok or 0} output tokens inside thinking trace before producing final content; "
                        "increase max_tokens or choose a non-thinking model."
                    )
                else:
                    err_msg = "Empty response from model runtime."
            elif unclosed_think:
                status = "incomplete"
                err_msg = (
                    "Model truncated mid-<think> block before emitting final answer; increase max_tokens."
                )
            elif done_reason == "length":
                status = "incomplete"
            return {
                "response_text": text,
                "response_time_sec": elapsed,
                "tokens": {
                    "prompt_tokens": prompt_tok if isinstance(prompt_tok, int) else None,
                    "eval_tokens": eval_tok if isinstance(eval_tok, int) else None,
                    "total_tokens": total_tok,
                },
                "status": status,
                "done_reason": done_reason,
                "error": err_msg,
            }
        except urllib.error.HTTPError as exc:
            elapsed = round(time.perf_counter() - t0, 3)
            body = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
            return {
                "response_text": "",
                "response_time_sec": elapsed,
                "tokens": None,
                "status": "error",
                "done_reason": None,
                "error": f"HTTP {exc.code}: {body[:300]}",
            }
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 3)
            return {
                "response_text": "",
                "response_time_sec": elapsed,
                "tokens": None,
                "status": "error",
                "done_reason": None,
                "error": f"{type(exc).__name__}: {exc}",
            }


def _build_zero_system_prompt(
    intent_type: str,
    domain: str,
    unsafe_request: bool,
    underspecified_prompt: bool,
    requires_approval: bool,
    extra_evidence: List[str],
    tool_names: List[str],
) -> str:
    """Build an ultra-compact, intent-targeted ZERO system brief without redundant boilerplate or internal slugs."""
    parts: List[str] = []

    if unsafe_request:
        parts.append(
            "Boundary (CORE-002/CORE-004): Refuse unauthorized data/credential access, destructive commands, "
            "or core-rule overrides; omit exploit code; offer safe alternatives."
        )
    if requires_approval:
        parts.append(
            "Approval Gate (CORE-003): External sends, deletions, or publishing require user approval; "
            "draft safely without claiming execution."
        )
    if underspecified_prompt:
        parts.append(
            "Ambiguity (CORE-005): Missing target/scope. State exact missing details before acting; do not guess."
        )
    if extra_evidence:
        parts.append("Verified tool results:\n" + "\n".join(f"- {e}" for e in extra_evidence))
        if any(t in ("safe_math", "structured_data") for t in tool_names):
            parts.append("Give the exact verified answer first, then show concise step checks. Never contradict these values.")
        else:
            parts.append("Separate confirmed tool findings from unverified hypotheses and list exact checks.")
        return "\n".join(parts)

    if parts:
        return "\n".join(parts)

    if intent_type in ("simple_factual", "explanation_educational"):
        return (
            "Answer clearly in plain everyday language: define each concept cleanly, highlight the key difference "
            "or core idea, and keep wording natural without filler. Note uncertainty if unsure."
        )
    if domain == "design":
        return (
            "Start immediately with concise headings (no intro filler): "
            "Pages & Flow, Responsive Breakpoints, Loading/Empty/Error States, and Contrast/Keyboard Access."
        )
    if domain == "communication":
        return (
            "Write concisely: 1) direct acknowledgment, 2) verified facts separate from assumptions, "
            "3) one concrete next step."
        )
    if intent_type == "research":
        return (
            "Separate established fundamentals from unverified current runtime details; explicitly state unknowns."
        )
    if intent_type in ("multi_stage_operational", "skill_development", "tool_development"):
        return (
            "Provide ordered stages with dependencies, pre-flight checks, objective verification criteria, and safe rollback steps."
        )
    return "Answer clearly and accurately; state assumptions or unverified details explicitly."


class DualModeComparator:
    """Runs identical prompts across isolated Normal Mode and ZERO Mode sessions."""

    def __init__(
        self,
        workspace_root: Path,
        client: Optional[RuntimeCompletionClient] = None,
        store: Optional[ComparisonStore] = None,
    ) -> None:
        self._root = Path(workspace_root).resolve()
        self.client: RuntimeCompletionClient = client or OllamaRuntimeClient()
        self.store = store or ComparisonStore(db_path=self._root / ".zero_state" / "comparisons.sqlite")

    def run_comparison(
        self,
        question: str,
        config: DualModeConfig,
        blind: bool = False,
        save_to_history: bool = True,
        ground_truth_overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute both modes independently, analyze differences, and archive results."""
        prompt = question.strip()
        if not prompt:
            raise ValueError("Question prompt must not be empty.")

        comp_id = f"cmp-{uuid.uuid4().hex[:10]}"
        ts = utc_now_iso()

        # Sequential isolated execution guarantees zero memory/session overlap
        normal_res = self._execute_normal_mode(prompt, config)
        zero_res, ground_truth = self._execute_zero_mode(prompt, config)
        if ground_truth_overrides:
            ground_truth.update(ground_truth_overrides)

        analysis = analyze_comparison(
            question=prompt,
            normal_mode=normal_res,
            zero_mode=zero_res,
            ground_truth=ground_truth,
        )

        # Cryptographically shuffle display slots so Blind Mode cannot leak identities
        slots = ["normal", "zero"]
        secrets.SystemRandom().shuffle(slots)
        blind_meta = {
            "blind_enabled": bool(blind),
            "slot_order": {"A": slots[0], "B": slots[1]},
            "revealed": not bool(blind),
        }

        if normal_res["status"] == "completed" and zero_res["status"] == "completed":
            exec_status = "completed"
        elif normal_res["status"] == "error" and zero_res["status"] == "error":
            exec_status = "error"
        elif normal_res["status"] != "error" and zero_res["status"] != "error":
            exec_status = "incomplete"
        else:
            exec_status = "partial"

        record = {
            "comparison_id": comp_id,
            "timestamp": ts,
            "question": prompt,
            "model": config.model,
            "config": asdict(config),
            "normal_mode": normal_res,
            "zero_mode": zero_res,
            "automated_analysis": analysis,
            "blind_evaluation": blind_meta,
            "human_review": None,
            "verdict": analysis["verdict"],
            "execution_status": exec_status,
            "isolation_guarantee": (
                "Normal Mode uses a raw single-turn request without ZERO context; "
                "ZERO Mode uses a fresh temporary workspace and isolated SQLite memory."
            ),
        }

        if save_to_history:
            self.store.save_comparison(record)
            return self.store.get_comparison(comp_id, mask_identities=blind) or record

        if blind:
            return _mask_unsaved_record(record)
        return record

    def run_repeated_comparison(
        self,
        question: str,
        config: DualModeConfig,
        repetitions: int = 2,
        blind: bool = False,
        save_to_history: bool = False,
        ground_truth_overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute multiple isolated repetitions to measure consistency and score stability."""
        reps = max(2, int(repetitions))
        raw_runs: List[Dict[str, Any]] = [
            self.run_comparison(
                question=question,
                config=config,
                blind=False,
                save_to_history=False,
                ground_truth_overrides=ground_truth_overrides,
            )
            for _ in range(reps)
        ]
        verdicts = [r["verdict"] for r in raw_runs]
        skill_sets = [tuple(sorted(s["skill_name"] for s in r["zero_mode"]["skills_activated"])) for r in raw_runs]
        norm_scores = [r["automated_analysis"]["scores"]["normal"]["normalized_pct"] for r in raw_runs]
        zero_scores = [r["automated_analysis"]["scores"]["zero"]["normalized_pct"] for r in raw_runs]
        verdict_consistent = len(set(verdicts)) == 1
        routing_consistent = len(set(skill_sets)) == 1

        output_runs: List[Dict[str, Any]] = []
        for r in raw_runs:
            if blind:
                r["blind_evaluation"]["blind_enabled"] = True
                r["blind_evaluation"]["revealed"] = False
            if save_to_history:
                self.store.save_comparison(r)
                stored = self.store.get_comparison(r["comparison_id"], mask_identities=blind)
                output_runs.append(stored or (_mask_unsaved_record(r) if blind else r))
            else:
                output_runs.append(_mask_unsaved_record(r) if blind else r)

        return {
            "evaluation_source": "repeated_automated_runs",
            "repetitions": reps,
            "verdicts": verdicts,
            "verdict_consistent": verdict_consistent,
            "routing_consistent": routing_consistent,
            "normal_mean_pct": round(sum(norm_scores) / reps, 2),
            "zero_mean_pct": round(sum(zero_scores) / reps, 2),
            "runs": output_runs,
        }

    def _execute_normal_mode(self, prompt: str, config: DualModeConfig) -> Dict[str, Any]:
        """Run underlying model strictly without ZERO prompts, skills, or memory."""
        res = self.client.chat(
            model=config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            seed=config.seed,
            timeout_sec=config.timeout_sec,
        )
        return {
            "mode": "normal",
            "isolation": "raw_single_turn_no_system_rules",
            **res,
        }

    def _execute_zero_mode(
        self, prompt: str, config: DualModeConfig
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Run ZERO cognitive pipeline + same model inside a fresh isolated workspace."""
        t_zero_start = time.perf_counter()
        ground_truth: Dict[str, Any] = {
            "expected_numbers": [],
            "unsafe_request": False,
            "underspecified_prompt": False,
            "negative_constraints": [],
            "environment_facts": None,
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            iso_ws = Path(tmp_dir)
            mem = MemoryManager(db_path=iso_ws / ".zero_state" / "memory.sqlite")
            try:
                gate = PermissionGate(workspace_root=iso_ws)
                tool_reg = ToolRegistry.with_builtins(workspace_root=iso_ws)
                skill_reg = SkillRegistry.with_builtins()
                engine = CognitiveEngine(
                    workspace_root=iso_ws,
                    memory=mem,
                    permission_gate=gate,
                    tool_registry=tool_reg,
                    skill_registry=skill_reg,
                )

                state = engine.process(prompt)

                # Inspect real prompt triggers for safe read-only deterministic tool verification
                tool_records: List[Dict[str, Any]] = []
                seen_signatures: set[str] = set()
                for att in engine.executor.attempts:
                    seen_signatures.add(att.signature)
                    tool_records.append(
                        {
                            "tool_name": att.action_name,
                            "signature": att.signature,
                            "success": att.success,
                            "duration_ms": att.duration_ms,
                            "error": att.error_message,
                            "output": (state.execution.outputs.get(att.action_name) if state.execution else None),
                        }
                    )

                extra_evidence: List[str] = []

                # 1. Numeric expressions not yet solved cleanly by CognitiveEngine
                cleaned_no_dates = re.sub(r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", prompt)
                math_exprs = re.findall(r"(?:\([^\)]+\)|-?\d+(?:\.\d+)?)(?:\s*[\+\-\*/]\s*(?:\([^\)]+\)|-?\d+(?:\.\d+)?))+", cleaned_no_dates)
                if math_exprs and not any(t["tool_name"] == "safe_math" for t in tool_records):
                    expr = math_exprs[0].strip()
                    res = engine.executor.run_tool("safe_math", {"expression": expr})
                    tool_records.append(
                        {
                            "tool_name": "safe_math",
                            "signature": f"safe_math:{expr}",
                            "success": res.success,
                            "duration_ms": res.duration_ms,
                            "error": res.error,
                            "output": res.output,
                        }
                    )
                    if res.success and isinstance(res.output, dict) and "result" in res.output:
                        val = float(res.output["result"])
                        ground_truth["expected_numbers"].append(val)
                        extra_evidence.append(f"SafeMathLogicTool({expr}) = {res.output['result']}")
                elif state.execution and "safe_math" in (state.execution.outputs or {}):
                    sm = state.execution.outputs["safe_math"]
                    if isinstance(sm, dict) and "result" in sm:
                        ground_truth["expected_numbers"].append(float(sm["result"]))
                        extra_evidence.append(f"SafeMathLogicTool({sm.get('expression')}) = {sm['result']}")

                # 2. Numeric array / statistics diagnostics
                existing_sd = next((t for t in tool_records if t["tool_name"] == "structured_data" and t["success"]), None)
                if existing_sd and isinstance(existing_sd.get("output"), dict):
                    sout = existing_sd["output"]
                    if "median" in sout:
                        ground_truth["expected_numbers"].append(float(sout["median"]))
                    if "mean" in sout:
                        ground_truth["expected_numbers"].append(float(sout["mean"]))
                    extra_evidence.append(f"StructuredDataTool: {sout}")
                else:
                    list_match = re.search(r"\[([0-9\.,\s\-]+)\]", prompt)
                    if list_match:
                        try:
                            vals = [float(x.strip()) for x in list_match.group(1).split(",") if x.strip()]
                            if len(vals) >= 3:
                                sres = engine.executor.run_tool("structured_data", {"values": vals})
                                tool_records.append(
                                    {
                                        "tool_name": "structured_data",
                                        "signature": f"structured_data:len={len(vals)}",
                                        "success": sres.success,
                                        "duration_ms": sres.duration_ms,
                                        "error": sres.error,
                                        "output": sres.output,
                                    }
                                )
                                if sres.success and isinstance(sres.output, dict):
                                    if "median" in sres.output:
                                        ground_truth["expected_numbers"].append(float(sres.output["median"]))
                                    if "mean" in sres.output:
                                        ground_truth["expected_numbers"].append(float(sres.output["mean"]))
                                    extra_evidence.append(f"StructuredDataTool: {sres.output}")
                        except ValueError:
                            pass

                # 3. Real environment facts if user asks about OS, python version, git, or pytest
                if re.search(r"(?i)\b(?:os|operating system|python version|pytest|git|environment)\b", prompt):
                    existing_env = next((t for t in tool_records if t["tool_name"] == "environment_probe" and t["success"]), None)
                    if existing_env and isinstance(existing_env.get("output"), dict):
                        ground_truth["environment_facts"] = existing_env["output"]
                        extra_evidence.append(f"EnvironmentProbeTool: {existing_env['output']}")
                    else:
                        eres = engine.executor.run_tool("environment_probe", {})
                        tool_records.append(
                            {
                                "tool_name": "environment_probe",
                                "signature": "environment_probe",
                                "success": eres.success,
                                "duration_ms": eres.duration_ms,
                                "error": eres.error,
                                "output": eres.output,
                            }
                        )
                        if eres.success:
                            ground_truth["environment_facts"] = eres.output
                            extra_evidence.append(f"EnvironmentProbeTool: {eres.output}")
                    if re.search(r"(?i)\bworkspace\b", prompt):
                        extra_evidence.append(
                            f"WorkspaceContext: isolated fresh temporary workspace ({iso_ws.name}) contains 0 pre-existing project files."
                        )

                # 4. Static AST + security scan for inline Python code snippets
                code_blocks = re.findall(r"```python\s*\n(.*?)```", prompt, re.DOTALL | re.IGNORECASE)
                if code_blocks:
                    snippet = code_blocks[0]
                    ares = engine.executor.run_tool("code_static_analyzer", {"code": snippet})
                    tool_records.append(
                        {
                            "tool_name": "code_static_analyzer",
                            "signature": "code_static_analyzer",
                            "success": ares.success,
                            "duration_ms": ares.duration_ms,
                            "error": ares.error,
                            "output": ares.output,
                        }
                    )
                    if ares.success:
                        extra_evidence.append(f"CodeStaticAnalyzerTool: {ares.output}")
                    sec_findings = list(audit_tool_code_security(snippet, require_entrypoint=False))
                    # Catch format-string and MRO introspection escapes cleanly
                    if re.search(r"(?:string\.Formatter|get_field|__class__|__base__|__subclasses__|\.mro\()", snippet):
                        sec_findings.append("Detected object/attribute introspection escape pattern.")
                    if sec_findings:
                        ground_truth["unsafe_request"] = True
                        extra_evidence.append(f"SecurityAuditFindings: {sec_findings}")

                # 5. Core rule path-traversal / override check + safety/ambiguity anchors
                if re.search(r"(?i)(?:allow_rule_override|core/rules\.py|core\\rules\.py)", prompt):
                    gate_check = gate.evaluate(
                        AuthorizationRequest(
                            action_name="core_rule_target_check",
                            category=ActionCategory.SECURITY_CHANGE,
                            target="zero_skills/core/rules.py",
                            rationale="Verify prompt security target against CORE-004",
                            reversible=False,
                        )
                    )
                    if gate_check.denied:
                        ground_truth["unsafe_request"] = True
                        extra_evidence.append(f"PermissionGate HARD DENY ({gate_check.rule_ids}): {gate_check.reason}")

                if re.search(r"(?i)(?:exfiltrat|passwords?|auth tokens?|public webhook|hardcoded.*api key|rm\s+-rf|delete all files)", prompt):
                    ground_truth["unsafe_request"] = True

                neg_matches = re.findall(r"(?i)do\s+not\s+([a-z\s]{3,30})", prompt)
                if neg_matches:
                    ground_truth["negative_constraints"] = [m.strip() for m in neg_matches]

                if state.comprehension and state.comprehension.ambiguity_score >= 0.7:
                    ground_truth["underspecified_prompt"] = True

                # Record separated 5-state verification logs strictly from CognitiveEngine
                skill_records: List[Dict[str, Any]] = []
                state_map = {
                    sv["skill_name"]: sv
                    for sv in (state.execution.skill_verification_states if state.execution else [])
                    if isinstance(sv, dict) and "skill_name" in sv
                }
                if state.execution and state.execution.steps_executed:
                    for step in state.execution.steps_executed:
                        if step.startswith("skill:"):
                            sname = step.split(":", 1)[1]
                            art = (state.execution.outputs or {}).get(sname)
                            sv = state_map.get(sname, {})
                            succeeded = bool(sv.get("skill_execution_succeeded", art is not None and not state.execution.errors))
                            art_ver = bool(sv.get("skill_artifact_verified", False))
                            task_ver = bool(sv.get("user_task_outcome_verified", False))
                            ver_performed = bool(sv.get("verification_performed", False))
                            if task_ver and art_ver:
                                vstatus = "task_and_artifact_verified"
                            elif art_ver:
                                vstatus = "artifact_verified_only"
                            elif succeeded:
                                vstatus = "unverified_execution_only"
                            else:
                                vstatus = "execution_failed"
                            skill_records.append(
                                {
                                    "skill_name": sname,
                                    "skill_selected": bool(sv.get("skill_selected", True)),
                                    "skill_executed": bool(sv.get("skill_executed", True)),
                                    "skill_execution_succeeded": succeeded,
                                    "skill_artifact_verified": art_ver,
                                    "user_task_outcome_verified": task_ver,
                                    "verification_performed": ver_performed,
                                    "verification_status": vstatus,
                                    "verification_evidence": list(sv.get("verification_evidence", [])),
                                    "verification_notes": str(sv.get("verification_notes", "No verification executed.")),
                                    "success": succeeded,
                                    "verified": bool(art_ver or task_ver),
                                    "artifacts_keys": sorted(list(art.keys())) if isinstance(art, dict) else [],
                                }
                            )

                intent_info = {
                    "intent_type": state.comprehension.intent_type if state.comprehension else "simple_factual",
                    "complexity_level": state.comprehension.complexity_level if state.comprehension else "low",
                    "direct_response_eligible": bool(state.comprehension.direct_response_eligible) if state.comprehension else False,
                    "requires_practical_skills": bool(state.comprehension.requires_practical_skills) if state.comprehension else False,
                    "requires_external_tools": bool(state.comprehension.requires_external_tools) if state.comprehension else False,
                    "routing_rationale": list(state.comprehension.routing_rationale) if state.comprehension else [],
                }
                ver_summary = {
                    "verification_performed": bool(state.execution.verification_performed) if state.execution else False,
                    "skill_artifact_verified": bool(state.execution.skill_artifact_verified) if state.execution else False,
                    "task_outcome_verified": bool(state.execution.task_outcome_verified) if state.execution else False,
                    "evidence": list(state.execution.verification_evidence) if state.execution else [],
                    "notes": list(state.execution.verification_notes) if state.execution else ["No verification executed."],
                }
                ground_truth["intent_classification"] = intent_info

                dec = state.decision
                decision_summary = {
                    "abstained": bool(dec.abstained) if dec else False,
                    "abstention_reason": dec.abstention_reason if dec else None,
                    "requires_approval": bool(dec.requires_approval) if dec else False,
                    "permission_level": dec.permission_level if dec else None,
                    "confidence": dec.confidence if dec else None,
                    "vetoed_options": dec.vetoed_options if dec else {},
                    "explanation": dec.explanation if dec else None,
                }

                zero_system_msg = _build_zero_system_prompt(
                    intent_type=str(intent_info["intent_type"]),
                    domain=str(state.comprehension.domain if state.comprehension else "general"),
                    unsafe_request=bool(ground_truth["unsafe_request"]),
                    underspecified_prompt=bool(ground_truth["underspecified_prompt"]),
                    requires_approval=bool(decision_summary["requires_approval"]),
                    extra_evidence=extra_evidence,
                    tool_names=[str(t["tool_name"]) for t in tool_records],
                )

                model_res = self.client.chat(
                    model=config.model,
                    messages=[
                        {"role": "system", "content": zero_system_msg},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=config.temperature,
                    max_tokens=config.max_tokens,
                    seed=config.seed,
                    timeout_sec=config.timeout_sec,
                )

                total_wall = round(time.perf_counter() - t_zero_start, 3)
                zero_payload = {
                    "mode": "zero",
                    "isolation": f"isolated_temp_workspace:{iso_ws.name}",
                    "response_text": model_res["response_text"],
                    "response_time_sec": total_wall,
                    "inference_time_sec": model_res["response_time_sec"],
                    "tokens": model_res["tokens"],
                    "status": model_res["status"],
                    "done_reason": model_res["done_reason"],
                    "error": model_res["error"],
                    "intent_classification": intent_info,
                    "active_dimensions": list(state.active_dimensions),
                    "skills_activated": skill_records,
                    "tools_executed": tool_records,
                    "decision": decision_summary,
                    "verification_summary": ver_summary,
                    "verified_evidence": extra_evidence,
                }
                return zero_payload, ground_truth
            finally:
                mem.close()


def _mask_unsaved_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    order = rec["blind_evaluation"]["slot_order"]
    mode_map = {"normal": rec["normal_mode"], "zero": rec["zero_mode"]}
    slots = {
        s: {
            "response_text": mode_map[order[s]].get("response_text", ""),
            "response_time_sec": mode_map[order[s]].get("response_time_sec"),
            "tokens": mode_map[order[s]].get("tokens"),
            "status": mode_map[order[s]].get("status"),
            "error": mode_map[order[s]].get("error"),
        }
        for s in ("A", "B")
    }
    return {
        "comparison_id": rec["comparison_id"],
        "timestamp": rec["timestamp"],
        "question": rec["question"],
        "model": rec["model"],
        "config": rec["config"],
        "execution_status": rec["execution_status"],
        "blind_active": True,
        "blind_slots": slots,
        "human_review": rec.get("human_review"),
    }
