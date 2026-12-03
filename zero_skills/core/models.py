# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Shared typed data models across cognitive layers and subsystems."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


class EpistemicStatus(str, Enum):
    """Epistemic classification distinguishing grounded facts from unverified claims."""

    OBSERVED_FACT = "observed_fact"
    VERIFIED_FACT = "verified_fact"
    ASSUMPTION = "assumption"
    INTERPRETATION = "interpretation"
    HYPOTHESIS = "hypothesis"
    UNKNOWN = "unknown"


@dataclass
class EpistemicClaim:
    """Statement explicitly tagged with epistemic status, provenance, and confidence."""

    statement: str
    status: EpistemicStatus
    confidence: float
    source: str
    evidence: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"Confidence must be in [0.0, 1.0], got {self.confidence}")

    def is_grounded(self) -> bool:
        """Return True only if the claim is an observed or independently verified fact."""
        return self.status in (EpistemicStatus.OBSERVED_FACT, EpistemicStatus.VERIFIED_FACT)


@dataclass
class PerceptionContext:
    """Layer 1 output separating raw observations, inferences, and missing inputs."""

    raw_input: str
    observed_items: List[EpistemicClaim] = field(default_factory=list)
    inferred_items: List[EpistemicClaim] = field(default_factory=list)
    missing_items: List[str] = field(default_factory=list)
    attachments: List[str] = field(default_factory=list)
    environment_snapshot: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ComprehensionResult:
    """Layer 2 output capturing objective, domain, intent, constraints, and ambiguity."""

    objective: str
    domain: str
    intent_type: str = "simple_factual"
    complexity_level: str = "low"
    direct_response_eligible: bool = False
    requires_practical_skills: bool = False
    requires_external_tools: bool = False
    routing_rationale: List[str] = field(default_factory=list)
    explicit_constraints: List[str] = field(default_factory=list)
    implicit_constraints: List[str] = field(default_factory=list)
    success_criteria: List[str] = field(default_factory=list)
    ambiguities: List[str] = field(default_factory=list)
    ambiguity_score: float = 0.0
    stakeholders: List[str] = field(default_factory=list)


@dataclass
class AttemptRecord:
    """Execution attempt log used by AQ and Reflection to detect loops and learn."""

    action_name: str
    signature: str
    success: bool
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    duration_ms: float = 0.0
    timestamp: str = field(default_factory=utc_now_iso)


@dataclass
class AlternativeOption:
    """Candidate action evaluated by Layer 6 Decision Engine."""

    option_id: str
    description: str
    action_category: str
    required_skills: List[str] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    expected_benefit: float = 0.5
    cost_estimate: float = 0.2
    short_term_effects: List[str] = field(default_factory=list)
    long_term_effects: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    uncertainty: float = 0.2
    reversibility_score: float = 1.0
    reversible: bool = True
    constraint_violations: List[str] = field(default_factory=list)
    utility_score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DecisionResult:
    """Layer 6 decision output with calibrated confidence and hard constraint audit."""

    desired_outcome: str
    mandatory_constraints: List[str]
    alternatives: List[AlternativeOption]
    selected_option: Optional[AlternativeOption]
    vetoed_options: Dict[str, List[str]] = field(default_factory=dict)
    permission_level: str = "independent"
    requires_approval: bool = False
    abstained: bool = False
    abstention_reason: Optional[str] = None
    confidence: float = 0.5
    explanation: str = ""


@dataclass
class ExecutionReport:
    """Layer 7 execution trace and separated 5-state verification outcome."""

    success: bool
    steps_executed: List[str] = field(default_factory=list)
    outputs: Dict[str, Any] = field(default_factory=dict)
    attempts: List[AttemptRecord] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    verified: bool = False
    skill_artifact_verified: bool = False
    task_outcome_verified: bool = False
    verification_performed: bool = False
    verification_evidence: List[str] = field(default_factory=list)
    skill_verification_states: List[Dict[str, Any]] = field(default_factory=list)
    verification_notes: List[str] = field(default_factory=list)


@dataclass
class ReflectionReport:
    """Layer 8 metacognitive evaluation after execution."""

    objective_achieved: bool
    expected_vs_actual: str
    reasoning_errors: List[str] = field(default_factory=list)
    unnecessary_operations: List[str] = field(default_factory=list)
    retained_lessons: List[str] = field(default_factory=list)
    improvement_candidates: List[str] = field(default_factory=list)
    unresolved_limitations: List[str] = field(default_factory=list)


@dataclass
class CognitiveState:
    """Unified state object flowing through cognitive processing layers 1-9."""

    task_id: str
    request_text: str
    perception: Optional[PerceptionContext] = None
    comprehension: Optional[ComprehensionResult] = None
    memory_snapshot: Dict[str, Any] = field(default_factory=dict)
    analysis: Dict[str, Any] = field(default_factory=dict)
    active_dimensions: List[str] = field(default_factory=list)
    dimension_reports: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    decision: Optional[DecisionResult] = None
    execution: Optional[ExecutionReport] = None
    reflection: Optional[ReflectionReport] = None
    learning_events: List[Dict[str, Any]] = field(default_factory=list)
    claims: List[EpistemicClaim] = field(default_factory=list)
    attempts: List[AttemptRecord] = field(default_factory=list)
    response_text: str = ""
