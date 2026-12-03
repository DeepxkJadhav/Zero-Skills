# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Core CognitiveBackend protocol and deterministic LocalAnalyticalBackend."""

from __future__ import annotations

from typing import Any, Dict, List, Protocol


class CognitiveBackend(Protocol):
    """Protocol for attaching an external analytical reasoning adapter under hard core boundaries."""

    def backend_info(self) -> Dict[str, Any]: ...

    def propose_hypotheses(self, objective: str, facts: List[str]) -> List[str]: ...


class LocalAnalyticalBackend:
    """Deterministic standalone backend when no external reasoning runtime is connected."""

    def backend_info(self) -> Dict[str, Any]:
        return {
            "mode": "local_deterministic",
            "external_backend_connected": False,
            "limitation": (
                "No external backend connected; cognitive layers operate using deterministic "
                "AST, graph, constraint, and rule-based analytical processors."
            ),
        }

    def propose_hypotheses(self, objective: str, facts: List[str]) -> List[str]:
        return [
            f"Verify observed inputs and preconditions for '{objective[:60]}' before execution.",
            f"Reconcile {len(facts)} grounded fact(s) and check for conflicting assumptions.",
        ]
