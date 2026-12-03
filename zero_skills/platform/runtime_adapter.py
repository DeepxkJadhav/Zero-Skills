# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Platform runtime adapter re-exporting CognitiveBackend and LocalAnalyticalBackend."""

from zero_skills.core.backend import CognitiveBackend, LocalAnalyticalBackend

__all__ = ["CognitiveBackend", "LocalAnalyticalBackend"]
