# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""I. Digital Intelligence (DQ): real environment capability probing and technical fit."""

from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

from zero_skills.core.models import CognitiveState
from zero_skills.dimensions.base import CognitiveDimension, DimensionReport


class DigitalDimension(CognitiveDimension):
    """Probes real OS, runtime tools, and workspace architecture to guide execution."""

    name = "DQ"

    _PROBED_EXECUTABLES = ("python", "git", "node", "npm", "pytest", "ruff")

    def __init__(self, workspace_root: Path | None = None) -> None:
        self._workspace_root = Path(workspace_root) if workspace_root else Path.cwd()

    def probe_environment(self) -> Dict[str, Any]:
        tools = {exe: shutil.which(exe) is not None for exe in self._PROBED_EXECUTABLES}
        ws_exists = self._workspace_root.exists()
        ws_writable = os.access(self._workspace_root, os.W_OK) if ws_exists else False
        return {
            "os": platform.system(),
            "os_release": platform.release(),
            "python_version": platform.python_version(),
            "executable": sys.executable,
            "workspace_root": str(self._workspace_root),
            "workspace_exists": ws_exists,
            "workspace_writable": ws_writable,
            "tools": tools,
        }

    def evaluate(self, state: CognitiveState) -> DimensionReport:
        profile = self.probe_environment()
        text = state.request_text.lower()
        limitations: List[str] = []
        recommendations: List[str] = []

        if "pytest" in text and not profile["tools"]["pytest"]:
            limitations.append("`pytest` binary is not installed in this environment.")
            recommendations.append("Use `python -m unittest` (Python stdlib) instead of `pytest`.")
        if not profile["workspace_writable"]:
            limitations.append(f"Workspace '{profile['workspace_root']}' is not writable.")
        if profile["os"] == "Windows":
            recommendations.append("Use pathlib/forward-safe Windows path handling; avoid POSIX-only shell commands.")

        if not recommendations:
            recommendations.append("Use verified Python stdlib and scoped workspace tools.")

        return DimensionReport(
            dimension=self.name,
            activated_reason="Digital environment, files, tooling, or software runtime interaction needed.",
            outputs={
                "environment_profile": profile,
                "technical_limitations": limitations,
                "automation_suitable": profile["tools"]["python"] and profile["workspace_writable"],
            },
            warnings=limitations,
            recommendations=recommendations,
        )
