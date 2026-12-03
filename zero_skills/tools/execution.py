# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Layer 7 Execution Engine: permission checks, loop guarding, execution, and verification."""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import Any, Dict, List, Optional

from zero_skills.core.models import AttemptRecord
from zero_skills.core.permissions import AuthorizationRequest, PermissionGate
from zero_skills.memory.manager import MemoryManager
from zero_skills.memory.stores import MemoryProvenance
from zero_skills.tools.base import ToolResult
from zero_skills.tools.registry import ToolRegistry


class ExecutionEngine:
    """Executes tools through PermissionGate with loop prevention and memory recording."""

    MAX_IDENTICAL_FAILURES = 2

    def __init__(
        self,
        registry: ToolRegistry,
        permission_gate: PermissionGate,
        memory: Optional[MemoryManager] = None,
    ) -> None:
        self._registry = registry
        self._gate = permission_gate
        self._memory = memory
        self._attempts: List[AttemptRecord] = []
        self._active_task_id: str = "tool_exec"

    @property
    def attempts(self) -> List[AttemptRecord]:
        return list(self._attempts)

    def reset_session_attempts(self, task_id: str = "tool_exec") -> None:
        self._attempts.clear()
        self._active_task_id = task_id

    def run_tool(self, tool_name: str, params: Dict[str, Any]) -> ToolResult:
        tool = self._registry.get(tool_name)
        if tool is None:
            return ToolResult(tool_name=tool_name, success=False, error=f"Tool '{tool_name}' not found.")

        signature = f"{tool_name}:{json.dumps(params, sort_keys=True, default=str)}"
        prior_fails = Counter(a.signature for a in self._attempts if not a.success)
        if prior_fails[signature] >= self.MAX_IDENTICAL_FAILURES:
            msg = (
                f"Execution loop blocked: '{tool_name}' failed {prior_fails[signature]} times with identical inputs. "
                "AQ pivot required."
            )
            self._attempts.append(
                AttemptRecord(tool_name, signature, False, "LoopBlocked", msg, 0.0)
            )
            return ToolResult(tool_name=tool_name, success=False, error=msg)

        target = str(params.get("relative_path") or params.get("path") or params.get("test_dir") or "")
        auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=f"run_tool:{tool_name}",
                category=tool.spec.action_category,
                target=target,
                rationale=f"Execute registered tool '{tool_name}'",
                reversible=tool.spec.safety_class.value != "restricted_gated",
            )
        )
        if not auth.allowed_autonomously:
            msg = f"Permission {auth.level.value}: {auth.reason}"
            self._attempts.append(AttemptRecord(tool_name, signature, False, "PermissionBlocked", msg, 0.0))
            return ToolResult(tool_name=tool_name, success=False, error=msg)

        t0 = time.perf_counter()
        result = tool.execute(params)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        result.duration_ms = round(elapsed_ms, 3)

        if result.success and not tool.verify_output(result):
            result.success = False
            result.verified = False
            result.error = "Tool output failed schema verification."

        attempt = AttemptRecord(
            action_name=tool_name,
            signature=signature,
            success=result.success,
            error_type=None if result.success else "ToolFailure",
            error_message=result.error,
            duration_ms=result.duration_ms,
        )
        self._attempts.append(attempt)

        if self._memory is not None:
            self._memory.experience.record_experience(
                task_id=self._active_task_id,
                domain="technical",
                summary=f"Executed tool '{tool_name}'",
                expected_outcome="Verified tool output",
                actual_outcome="success" if result.success else (result.error or "failed"),
                success=result.success,
                provenance=MemoryProvenance.EXECUTED if result.success else MemoryProvenance.FAILED_ATTEMPT,
                lesson="" if result.success else f"Avoid repeating failing call {signature}",
            )
        return result
