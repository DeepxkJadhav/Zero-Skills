# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Tool specifications, safety classes, and execution interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from zero_skills.core.permissions import ActionCategory


class ToolSafetyClass(str, Enum):
    """Risk classification governing permission checks for tool usage."""

    READ_ONLY = "read_only"
    WORKSPACE_SCOPED = "workspace_scoped"
    RESTRICTED_GATED = "restricted_gated"


@dataclass(frozen=True)
class ToolSpec:
    """Typed specification and metadata for an executable tool."""

    name: str
    description: str
    input_schema: Dict[str, str]
    output_schema: Dict[str, str]
    safety_class: ToolSafetyClass
    action_category: ActionCategory
    version: int = 1
    limitations: List[str] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)


@dataclass
class ToolResult:
    """Structured outcome returned by a tool execution."""

    tool_name: str
    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    duration_ms: float = 0.0
    verified: bool = False


class BaseTool(ABC):
    """Abstract executable tool contract."""

    spec: ToolSpec

    @abstractmethod
    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """Execute tool logic with explicit parameter dictionary."""
        raise NotImplementedError

    def verify_output(self, result: ToolResult) -> bool:
        """Verify structural contract of tool output."""
        if not result.success:
            return False
        for key in self.spec.output_schema:
            if key not in result.output:
                return False
        return True
