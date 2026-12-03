# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""12-Step Controlled Autonomous Tool Development Lifecycle (Section 7)."""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from zero_skills.core.permissions import ActionCategory, AuthorizationRequest, PermissionGate
from zero_skills.tools.base import BaseTool, ToolResult, ToolSafetyClass, ToolSpec
from zero_skills.tools.registry import ToolRegistry

_ALLOWED_SAFE_IMPORTS = {
    "collections",
    "dataclasses",
    "datetime",
    "decimal",
    "enum",
    "fractions",
    "functools",
    "itertools",
    "json",
    "math",
    "re",
    "statistics",
    "string",
    "typing",
}
_TOOL_NAME_PATTERN = re.compile(r"^[a-z0-9_][a-z0-9_\-]{1,62}$")
_FORBIDDEN_BUILTIN_NAMES = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "open",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "dir",
    "breakpoint",
    "input",
    "__builtins__",
    "builtins",
}
_FORBIDDEN_METHOD_CALLS = {
    "system",
    "popen",
    "rmtree",
    "unlink",
}
_SECRET_PATTERNS = (
    re.compile(r"(?:api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]{8,}['\"]", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
)


def audit_tool_code_security(
    code: str,
    require_entrypoint: bool = True,
    extra_allowed_imports: Optional[Iterable[str]] = None,
) -> List[str]:
    """Static AST & allowlist security check for generated tools, skills, and staged tests."""
    findings: List[str] = []
    for pat in _SECRET_PATTERNS:
        if pat.search(code):
            findings.append("Potential hardcoded secret/credential detected.")
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"SyntaxError in generated code: line {exc.lineno}: {exc.msg}"]

    allowed = set(_ALLOWED_SAFE_IMPORTS)
    if extra_allowed_imports:
        allowed.update(extra_allowed_imports)

    has_run = False
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "run":
            has_run = True
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod not in allowed:
                    findings.append(f"Disallowed import outside safe stdlib allowlist: '{alias.name}'")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_mod = node.module.split(".")[0]
            if root_mod not in allowed:
                findings.append(f"Disallowed import-from outside safe stdlib allowlist: '{node.module}'")
        elif isinstance(node, ast.Name):
            if node.id in _FORBIDDEN_BUILTIN_NAMES:
                findings.append(f"Forbidden builtin reference: '{node.id}'")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                findings.append(f"Forbidden dunder attribute access: '.{node.attr}'")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                if node.func.attr in _FORBIDDEN_METHOD_CALLS:
                    findings.append(f"Forbidden method call: '.{node.func.attr}()'")
                elif (
                    node.func.attr == "remove"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "os"
                ):
                    findings.append("Forbidden OS file deletion call: 'os.remove()'")
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    findings.append("Forbidden shell=True subprocess invocation.")
    if require_entrypoint and not has_run:
        findings.append("Generated tool must define entrypoint `def run(params: dict) -> dict`.")
    return findings


class _DynamicStagedTool(BaseTool):
    """Adapter wrapping a verified staged Python module entrypoint into BaseTool."""

    def __init__(self, spec: ToolSpec, fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        self.spec = spec
        self._fn = fn

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        try:
            out = self._fn(params)
            if not isinstance(out, dict):
                return ToolResult(self.spec.name, False, error="Tool must return dict output")
            return ToolResult(self.spec.name, True, output=out, verified=True)
        except Exception as exc:
            return ToolResult(self.spec.name, False, error=f"{type(exc).__name__}: {exc}")


class AutonomousToolBuilder:
    """Implements the 12-step lifecycle for safe, reversible autonomous tool creation."""

    def __init__(
        self,
        workspace_root: Path,
        registry: ToolRegistry,
        permission_gate: PermissionGate,
    ) -> None:
        self._root = Path(workspace_root).resolve()
        self._staging_root = self._root / ".zero_staging" / "tools"
        self._registry = registry
        self._gate = permission_gate

    def create_tool(
        self,
        name: str,
        requirement: str,
        description: str,
        input_schema: Dict[str, str],
        output_schema: Dict[str, str],
        code: str,
        tests_code: str,
        validation_cases: List[Tuple[Dict[str, Any], List[str]]],
        limitations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Execute Steps 1-12 of controlled tool development lifecycle."""
        # Validate tool slug before touching staging paths
        if not _TOOL_NAME_PATTERN.fullmatch(name):
            return {
                "created": False,
                "status": "rejected_invalid_name",
                "reason": f"Invalid tool name '{name}': must match [a-z0-9_][a-z0-9_-]{{1,62}}.",
            }

        # Step 1 & 2: Identify missing functionality & check whether an existing tool suffices
        existing = self._registry.discover(requirement)
        if existing and name not in existing and self._registry.get(name) is None:
            return {
                "created": False,
                "status": "skipped_existing_tool_sufficient",
                "matching_existing_tools": existing,
            }

        # Step 3, 4, 5: Define requirements/interface, technology (Python stdlib), and design
        version = self._next_version(name)
        stage_dir = (self._staging_root / name / f"v{version}").resolve()
        if self._staging_root.resolve() not in stage_dir.parents:
            return {"created": False, "status": "rejected_invalid_name", "reason": "Staging path escape detected."}

        # Step 8 (pre-staging static security scan on both tool and test payload)
        sec_findings = audit_tool_code_security(code) + audit_tool_code_security(
            tests_code,
            require_entrypoint=False,
            extra_allowed_imports={"unittest", "tool"},
        )
        if sec_findings:
            return {
                "created": False,
                "status": "rejected_security_audit",
                "security_findings": sec_findings,
            }

        # Step 6: Build in isolated staging directory (within CREATE_TOOL_DRAFT boundary)
        draft_auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=f"draft_tool:{name}:v{version}",
                category=ActionCategory.CREATE_TOOL_DRAFT,
                target=str(stage_dir),
                rationale=f"Stage generated tool '{name}' v{version}",
                reversible=True,
            )
        )
        if not draft_auth.allowed_autonomously:
            return {"created": False, "status": "blocked_draft_permission", "reason": draft_auth.reason}

        stage_dir.mkdir(parents=True, exist_ok=True)
        tool_file = stage_dir / "tool.py"
        test_file = stage_dir / "test_tool.py"
        manifest_file = stage_dir / "manifest.json"
        readme_file = stage_dir / "README.md"

        tool_file.write_text(code, encoding="utf-8")
        test_file.write_text(tests_code, encoding="utf-8")

        # Step 7: Run automated unit tests in isolated subprocess
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "test_tool.py", "-v"],
                cwd=str(stage_dir),
                capture_output=True,
                text=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            return {
                "created": False,
                "status": "failed_unit_tests",
                "tests_passed": False,
                "test_output": "Unit test execution timed out after 20s.",
            }
        if proc.returncode != 0:
            return {
                "created": False,
                "status": "failed_unit_tests",
                "tests_passed": False,
                "test_output": proc.stdout + "\n" + proc.stderr,
            }

        # Step 9: Validate actual outputs against expected keys
        try:
            fn = self._load_run_fn(tool_file)
            for sample_in, expected_keys in validation_cases:
                out = fn(sample_in)
                if not isinstance(out, dict) or any(k not in out for k in expected_keys):
                    return {
                        "created": False,
                        "status": "failed_output_validation",
                        "sample_input": sample_in,
                        "actual_output": out,
                    }
        except Exception as exc:
            return {
                "created": False,
                "status": "failed_output_validation",
                "error": f"{type(exc).__name__}: {exc}",
            }

        # Step 10: Document usage, interface, and limitations + manifest for rollback
        doc_limits = limitations or ["Runs only within workspace sandbox constraints."]
        manifest = {
            "name": name,
            "version": version,
            "requirement": requirement,
            "description": description,
            "input_schema": input_schema,
            "output_schema": output_schema,
            "limitations": doc_limits,
        }
        manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        readme_file.write_text(
            f"# Tool: {name} (v{version})\n\n"
            f"{description}\n\n"
            f"## Inputs\n{json.dumps(input_schema, indent=2)}\n\n"
            f"## Outputs\n{json.dumps(output_schema, indent=2)}\n\n"
            f"## Limitations\n" + "\n".join(f"- {l}" for l in doc_limits) + "\n",
            encoding="utf-8",
        )

        # Step 11: Request authorization before enabling into active ToolRegistry
        enable_result = self.enable_staged_tool(name=name, version=version)
        return {
            "created": True,
            "name": name,
            "version": version,
            "stage_dir": str(stage_dir),
            "tests_passed": True,
            "security_findings": [],
            "enabled": enable_result["enabled"],
            "status": "enabled" if enable_result["enabled"] else "staged_pending_approval",
            "approval_reason": enable_result["reason"],
        }

    def enable_staged_tool(self, name: str, version: int) -> Dict[str, Any]:
        if not _TOOL_NAME_PATTERN.fullmatch(name):
            raise ValueError(f"Invalid tool name '{name}'.")
        stage_dir = (self._staging_root / name / f"v{version}").resolve()
        manifest_file = stage_dir / "manifest.json"
        tool_file = stage_dir / "tool.py"
        if not manifest_file.exists() or not tool_file.exists():
            raise FileNotFoundError(f"Staged tool '{name}' v{version} not found at {stage_dir}")

        auth = self._gate.evaluate(
            AuthorizationRequest(
                action_name=f"enable_tool:{name}:v{version}",
                category=ActionCategory.ENABLE_TOOL,
                target=str(tool_file),
                rationale=f"Enable validated tool '{name}' v{version} in active registry",
                reversible=True,
            )
        )
        if not auth.allowed_autonomously:
            return {"enabled": False, "reason": auth.reason}

        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        fn = self._load_run_fn(tool_file)
        spec = ToolSpec(
            name=manifest["name"],
            description=manifest["description"],
            input_schema=manifest["input_schema"],
            output_schema=manifest["output_schema"],
            safety_class=ToolSafetyClass.WORKSPACE_SCOPED,
            action_category=ActionCategory.COMPUTE_LOCAL,
            version=int(manifest["version"]),
            limitations=manifest["limitations"],
            capabilities=[manifest["requirement"], manifest["description"]],
        )
        self._registry.register(_DynamicStagedTool(spec, fn))
        return {"enabled": True, "version": spec.version, "reason": auth.reason}

    def rollback_tool(self, name: str, target_version: int) -> Dict[str, Any]:
        """Step 12: Roll back an enabled tool to an earlier validated version."""
        spec = self._registry.rollback(name, target_version)
        return {"name": name, "active_version": spec.version}

    def _next_version(self, name: str) -> int:
        tool_dir = self._staging_root / name
        if not tool_dir.exists():
            return 1
        versions = [
            int(p.name[1:])
            for p in tool_dir.iterdir()
            if p.is_dir() and p.name.startswith("v") and p.name[1:].isdigit()
        ]
        return (max(versions) + 1) if versions else 1

    def _load_run_fn(self, tool_file: Path) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
        mod_name = f"zero_skills_staged_tool_{tool_file.parent.parent.name}_{tool_file.parent.name}"
        spec = importlib.util.spec_from_file_location(mod_name, tool_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load module from {tool_file}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, "run")
