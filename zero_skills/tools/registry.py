# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Tool registry supporting discovery, versioning, and rollback."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from zero_skills.tools.base import BaseTool, ToolSpec
from zero_skills.tools.builtins import (
    ArtifactWriterTool,
    CodeStaticAnalyzerTool,
    EnvironmentProbeTool,
    SafeMathLogicTool,
    StructuredDataTool,
    TestRunnerTool,
    WorkspaceInspectTool,
)


class ToolRegistry:
    """Manages active tools, capability discovery, and versioned snapshots."""

    def __init__(self) -> None:
        self._tools: Dict[str, BaseTool] = {}
        self._versions: Dict[str, Dict[int, BaseTool]] = {}

    @classmethod
    def with_builtins(cls, workspace_root: Path) -> "ToolRegistry":
        reg = cls()
        for tool in (
            WorkspaceInspectTool(workspace_root),
            SafeMathLogicTool(),
            CodeStaticAnalyzerTool(),
            StructuredDataTool(),
            EnvironmentProbeTool(),
            ArtifactWriterTool(workspace_root),
            TestRunnerTool(workspace_root),
        ):
            reg.register(tool)
        return reg

    def register(self, tool: BaseTool) -> None:
        name = tool.spec.name
        ver = tool.spec.version
        self._tools[name] = tool
        self._versions.setdefault(name, {})[ver] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def list_specs(self) -> List[ToolSpec]:
        return [t.spec for t in self._tools.values()]

    def discover(self, query: str) -> List[str]:
        """Find registered tools with strong semantic/token overlap against query."""
        tokens = {tok.strip().lower() for tok in query.replace("_", " ").split() if len(tok.strip()) >= 3}
        if not tokens:
            return []
        min_matches = 2 if len(tokens) >= 2 else 1
        matches: List[tuple[int, str]] = []
        for name, tool in self._tools.items():
            haystack = " ".join(
                [name.replace("_", " "), tool.spec.description, *tool.spec.capabilities]
            ).lower()
            score = sum(1 for tok in tokens if tok in haystack)
            if score >= min_matches:
                matches.append((score, name))
        matches.sort(key=lambda item: (-item[0], item[1]))
        return [name for _, name in matches]

    def rollback(self, name: str, target_version: int) -> ToolSpec:
        versions = self._versions.get(name, {})
        if target_version not in versions:
            raise ValueError(f"Version {target_version} unavailable for tool '{name}'.")
        tool = versions[target_version]
        self._tools[name] = tool
        return tool.spec
