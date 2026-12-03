# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Platform runtime bindings (workspace SKILL.md bridge and backend adapters)."""

from zero_skills.platform.runtime_adapter import CognitiveBackend, LocalAnalyticalBackend
from zero_skills.platform.skill_bridge import discover_workspace_skills, export_skill_to_workspace

__all__ = [
    "CognitiveBackend",
    "LocalAnalyticalBackend",
    "discover_workspace_skills",
    "export_skill_to_workspace",
]
