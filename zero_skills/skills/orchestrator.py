# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Multi-skill collaboration and pipeline orchestrator (Section 10)."""

from __future__ import annotations

from typing import Any, Dict, List

from zero_skills.skills.registry import SkillRegistry
from zero_skills.skills.schema import SkillInput, SkillOutput
from zero_skills.tools.execution import ExecutionEngine


class SkillOrchestrator:
    """Chains multiple modular skills with typed handoffs, verification, and recovery."""

    def __init__(self, registry: SkillRegistry, executor: ExecutionEngine) -> None:
        self._registry = registry
        self._executor = executor

    def run_pipeline(self, skill_names: List[str], initial_input: SkillInput) -> Dict[str, Any]:
        upstream: Dict[str, Dict[str, Any]] = dict(initial_input.upstream_outputs)
        step_results: List[Dict[str, Any]] = []
        overall_success = True

        for skill_name in skill_names:
            skill = self._registry.get(skill_name)
            if skill is None:
                err_out = SkillOutput(
                    skill_name=skill_name,
                    success=False,
                    summary=f"Missing skill '{skill_name}'",
                    error=f"Skill '{skill_name}' not registered",
                )
                step_results.append({"skill": skill_name, "output": err_out})
                overall_success = False
                break

            step_input = SkillInput(
                objective=initial_input.objective,
                context=dict(initial_input.context),
                upstream_outputs=dict(upstream),
            )
            out = skill.execute(step_input, self._executor)
            if not out.success:
                recovered = skill.recover(out.error or "execution failure", step_input, self._executor)
                out = recovered if recovered.success else out

            if out.success:
                out.skill_selected = True
                out.skill_executed = True
                out.skill_execution_succeeded = True
                out.verified = skill.verify(out)
                upstream[skill_name] = dict(out.artifacts)
            else:
                out.skill_selected = True
                out.skill_executed = True
                out.skill_execution_succeeded = False
                overall_success = False

            step_results.append({"skill": skill_name, "output": out})
            if not out.success:
                break

        return {
            "success": overall_success,
            "steps": step_results,
            "final_artifacts": upstream,
            "skill_verification_states": [item["output"].verification_state() for item in step_results],
        }
