"""Platform runtime adapter re-exporting CognitiveBackend and LocalAnalyticalBackend."""

from zero_skills.core.backend import CognitiveBackend, LocalAnalyticalBackend

__all__ = ["CognitiveBackend", "LocalAnalyticalBackend"]
