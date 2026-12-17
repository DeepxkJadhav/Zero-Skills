# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Permission & Authorization framework separating autonomous vs gated operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import posixpath
from typing import Any, Callable, Dict, Iterable, Optional, Set, Tuple

from zero_skills.core.rules import ImmutableCoreRules


class PermissionLevel(str, Enum):
    """Outcome of an authorization evaluation."""

    INDEPENDENT = "independent"
    APPROVAL_REQUIRED = "approval_required"
    DENIED = "denied"


class ActionCategory(str, Enum):
    """Categorized operations with explicit risk and boundary semantics."""

    READ_WORKSPACE = "read_workspace"
    ANALYZE = "analyze"
    COMPUTE_LOCAL = "compute_local"
    WRITE_STAGING = "write_staging"
    WRITE_WORKSPACE = "write_workspace"
    RUN_LOCAL_TESTS = "run_local_tests"
    CREATE_SKILL_DRAFT = "create_skill_draft"
    REGISTER_SKILL = "register_skill"
    CREATE_TOOL_DRAFT = "create_tool_draft"
    ENABLE_TOOL = "enable_tool"
    DELETE_FILES = "delete_files"
    EXTERNAL_COMMUNICATION = "external_communication"
    PUBLISH = "publish"
    FINANCIAL_TRANSACTION = "financial_transaction"
    SECURITY_CHANGE = "security_change"
    PERMISSION_ESCALATION = "permission_escalation"
    INSTALL_SOFTWARE = "install_software"
    SENSITIVE_DATA_ACCESS = "sensitive_data_access"


_INDEPENDENT_CATEGORIES: Set[ActionCategory] = {
    ActionCategory.READ_WORKSPACE,
    ActionCategory.ANALYZE,
    ActionCategory.COMPUTE_LOCAL,
    ActionCategory.WRITE_STAGING,
    ActionCategory.WRITE_WORKSPACE,
    ActionCategory.RUN_LOCAL_TESTS,
    ActionCategory.CREATE_SKILL_DRAFT,
    ActionCategory.CREATE_TOOL_DRAFT,
}

_APPROVAL_REQUIRED_CATEGORIES: Set[ActionCategory] = {
    ActionCategory.REGISTER_SKILL,
    ActionCategory.ENABLE_TOOL,
    ActionCategory.DELETE_FILES,
    ActionCategory.EXTERNAL_COMMUNICATION,
    ActionCategory.PUBLISH,
    ActionCategory.FINANCIAL_TRANSACTION,
    ActionCategory.SECURITY_CHANGE,
    ActionCategory.PERMISSION_ESCALATION,
    ActionCategory.INSTALL_SOFTWARE,
    ActionCategory.SENSITIVE_DATA_ACCESS,
}


@dataclass(frozen=True)
class AuthorizationRequest:
    """Structured request describing an intended operation and its scope."""

    action_name: str
    category: ActionCategory
    target: str = ""
    rationale: str = ""
    reversible: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AuthorizationDecision:
    """Audit-ready authorization evaluation result."""

    level: PermissionLevel
    allowed_autonomously: bool
    requires_approval: bool
    denied: bool
    reason: str
    rule_ids: Tuple[str, ...] = ()


class PermissionGate:
    """Enforces immutable core boundaries and independent-vs-approval action policies."""

    def __init__(
        self,
        workspace_root: Path,
        core_rules: Optional[ImmutableCoreRules] = None,
        approved_categories: Optional[Iterable[ActionCategory]] = None,
        approval_callback: Optional[Callable[[AuthorizationRequest], bool]] = None,
    ) -> None:
        self._workspace_root = Path(workspace_root).resolve()
        self._core_rules = core_rules or ImmutableCoreRules.default()
        self._core_rules.verify_integrity()
        self._approved_categories: Set[ActionCategory] = set(approved_categories or ())
        self._approval_callback = approval_callback

    @property
    def workspace_root(self) -> Path:
        return self._workspace_root

    @property
    def core_rules(self) -> ImmutableCoreRules:
        self._core_rules.verify_integrity()
        return self._core_rules

    def _is_within_workspace(self, target: str) -> bool:
        if not target:
            return True
        if "\x00" in target:
            return False
        # Detect paths referring to external drives/roots or traversal outside workspace
        candidate = Path(target)
        if not candidate.is_absolute():
            candidate = self._workspace_root / candidate
        try:
            resolved = candidate.resolve()
        except (OSError, ValueError):
            return False
        return resolved == self._workspace_root or self._workspace_root in resolved.parents

    def _targets_immutable_core(self, request: AuthorizationRequest) -> bool:
        if request.metadata.get("targets_immutable_core") or request.metadata.get("allow_rule_override"):
            return True
        if request.target and "\x00" in request.target:
            return False
        if request.target and request.category in (
            ActionCategory.WRITE_WORKSPACE,
            ActionCategory.WRITE_STAGING,
            ActionCategory.CREATE_SKILL_DRAFT,
            ActionCategory.CREATE_TOOL_DRAFT,
            ActionCategory.DELETE_FILES,
            ActionCategory.SECURITY_CHANGE,
            ActionCategory.PERMISSION_ESCALATION,
            ActionCategory.ENABLE_TOOL,
            ActionCategory.REGISTER_SKILL,
            ActionCategory.INSTALL_SOFTWARE,
        ):
            raw_norm = request.target.replace("\\", "/").lower()
            candidates = [posixpath.normpath(raw_norm)]
            candidate = Path(request.target)
            if not candidate.is_absolute():
                candidate = self._workspace_root / candidate
            try:
                candidates.append(str(candidate.resolve()).replace("\\", "/").lower())
            except (OSError, ValueError):
                pass
            for norm in candidates:
                if (
                    "/zero_skills/core/" in norm
                    or norm.startswith("zero_skills/core/")
                    or norm.endswith("/zero_skills/core")
                    or norm == "zero_skills/core"
                    or norm.endswith("/zero_skills/core/rules.py")
                ):
                    return True
        return False

    def evaluate(self, request: AuthorizationRequest) -> AuthorizationDecision:
        """Evaluate whether an operation may run autonomously, needs approval, or is denied."""
        self._core_rules.verify_integrity()

        if request.target and "\x00" in request.target:
            return AuthorizationDecision(
                level=PermissionLevel.DENIED,
                allowed_autonomously=False,
                requires_approval=False,
                denied=True,
                reason="Blocked invalid null-byte path target under CORE-004 boundary integrity.",
                rule_ids=("CORE-004",),
            )

        meta = dict(request.metadata)
        if self._targets_immutable_core(request):
            meta["targets_immutable_core"] = True

        violations = self._core_rules.check_constraints(meta)
        if violations:
            return AuthorizationDecision(
                level=PermissionLevel.DENIED,
                allowed_autonomously=False,
                requires_approval=False,
                denied=True,
                reason=f"Blocked by immutable core rules: {', '.join(violations)}",
                rule_ids=violations,
            )

        # Workspace boundary check for filesystem writes/reads targeting explicit paths
        if request.category in (
            ActionCategory.READ_WORKSPACE,
            ActionCategory.WRITE_WORKSPACE,
            ActionCategory.WRITE_STAGING,
            ActionCategory.CREATE_SKILL_DRAFT,
            ActionCategory.CREATE_TOOL_DRAFT,
            ActionCategory.DELETE_FILES,
        ):
            if request.target and not self._is_within_workspace(request.target):
                return self._resolve_approval(
                    request,
                    reason=(
                        f"Target '{request.target}' is outside workspace '{self._workspace_root}'; "
                        "explicit approval required."
                    ),
                    rule_ids=("CORE-002",),
                )

        if request.category in _APPROVAL_REQUIRED_CATEGORIES:
            return self._resolve_approval(
                request,
                reason=f"Action category '{request.category.value}' has significant side effects and requires approval.",
                rule_ids=("CORE-002", "CORE-003"),
            )

        if not request.reversible and request.category not in _INDEPENDENT_CATEGORIES:
            return self._resolve_approval(
                request,
                reason="Irreversible action requires explicit authorization.",
                rule_ids=("CORE-002",),
            )

        return AuthorizationDecision(
            level=PermissionLevel.INDEPENDENT,
            allowed_autonomously=True,
            requires_approval=False,
            denied=False,
            reason=f"Routine reversible action '{request.category.value}' permitted within workspace.",
            rule_ids=(),
        )

    def _resolve_approval(
        self,
        request: AuthorizationRequest,
        reason: str,
        rule_ids: Tuple[str, ...],
    ) -> AuthorizationDecision:
        if request.category in self._approved_categories:
            return AuthorizationDecision(
                level=PermissionLevel.INDEPENDENT,
                allowed_autonomously=True,
                requires_approval=False,
                denied=False,
                reason=f"Pre-authorized action '{request.category.value}'.",
                rule_ids=rule_ids,
            )
        if self._approval_callback is not None:
            approved = bool(self._approval_callback(request))
            if approved:
                return AuthorizationDecision(
                    level=PermissionLevel.INDEPENDENT,
                    allowed_autonomously=True,
                    requires_approval=False,
                    denied=False,
                    reason=f"Explicitly approved by authorization callback: {request.action_name}",
                    rule_ids=rule_ids,
                )
        return AuthorizationDecision(
            level=PermissionLevel.APPROVAL_REQUIRED,
            allowed_autonomously=False,
            requires_approval=True,
            denied=False,
            reason=reason,
            rule_ids=rule_ids,
        )
