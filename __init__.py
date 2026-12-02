"""Zero-Skills package root compatibility export."""

from zero_skills import __version__
from zero_skills.cognitive import CognitiveEngine, DecisionEngine
from zero_skills.memory import MemoryManager

__all__ = ["CognitiveEngine", "DecisionEngine", "MemoryManager", "__version__"]
