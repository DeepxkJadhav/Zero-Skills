# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Built-in operational tools for workspace inspection, math, AST analysis, data, env, artifacts, and tests."""

from __future__ import annotations

import ast
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from zero_skills.core.math_utils import safe_eval_arithmetic
from zero_skills.core.permissions import ActionCategory
from zero_skills.tools.base import BaseTool, ToolResult, ToolSafetyClass, ToolSpec


class WorkspaceInspectTool(BaseTool):
    """Inspects files and contents strictly inside the configured workspace root."""

    def __init__(self, workspace_root: Path) -> None:
        self._root = Path(workspace_root).resolve()
        self.spec = ToolSpec(
            name="workspace_inspect",
            description="List or read files strictly inside workspace root",
            input_schema={"action": "list|read"},
            output_schema={"files": "list|optional"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.READ_WORKSPACE,
            limitations=["Cannot read outside workspace root", "Truncates large files"],
            capabilities=["list files", "read workspace files", "inspect repository"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        action = params.get("action", "list")
        if action == "list":
            rel = params.get("subdir", "")
            target = (self._root / rel).resolve()
            if target != self._root and self._root not in target.parents:
                return ToolResult(self.spec.name, False, error="Target escapes workspace root")
            if not target.exists():
                return ToolResult(self.spec.name, False, error=f"Directory not found: {target}")
            files = sorted(
                str(p.relative_to(self._root)).replace("\\", "/")
                for p in target.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            )
            return ToolResult(self.spec.name, True, output={"files": files, "count": len(files)}, verified=True)

        if action == "read":
            rel_path = str(params.get("path", ""))
            target = (self._root / rel_path).resolve()
            if self._root not in target.parents and target != self._root:
                return ToolResult(self.spec.name, False, error="Target escapes workspace root")
            if not target.is_file():
                return ToolResult(self.spec.name, False, error=f"File not found: {rel_path}")
            max_chars = int(params.get("max_chars", 8000))
            content = target.read_text(encoding="utf-8", errors="replace")[:max_chars]
            return ToolResult(
                self.spec.name,
                True,
                output={"files": [rel_path], "content": content, "length": len(content)},
                verified=True,
            )
        return ToolResult(self.spec.name, False, error=f"Unsupported action: {action}")


class SafeMathLogicTool(BaseTool):
    """Evaluates arithmetic expressions safely without eval()."""

    def __init__(self) -> None:
        self.spec = ToolSpec(
            name="safe_math",
            description="Safely evaluate arithmetic math expressions using AST whitelist",
            input_schema={"expression": "str"},
            output_schema={"result": "number"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.COMPUTE_LOCAL,
            limitations=["Supports basic numeric arithmetic only; no variables or symbolic integration"],
            capabilities=["evaluate arithmetic", "math calculation", "numeric verification"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        expr = str(params.get("expression", "")).strip()
        if not expr:
            return ToolResult(self.spec.name, False, error="Missing 'expression' parameter")
        try:
            result = safe_eval_arithmetic(expr)
            return ToolResult(
                self.spec.name,
                True,
                output={"expression": expr, "result": result},
                verified=True,
            )
        except Exception as exc:
            return ToolResult(self.spec.name, False, error=f"{type(exc).__name__}: {exc}")


class CodeStaticAnalyzerTool(BaseTool):
    """Performs AST structural inspection on Python source code."""

    def __init__(self) -> None:
        self.spec = ToolSpec(
            name="code_static_analyzer",
            description="Inspect Python AST functions, classes, imports, and syntax validity",
            input_schema={"code": "str"},
            output_schema={"functions": "list", "classes": "list", "imports": "list"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.ANALYZE,
            limitations=["Python syntax only"],
            capabilities=["static code analysis", "ast inspect", "code structure"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        code = str(params.get("code", ""))
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return ToolResult(self.spec.name, False, error=f"SyntaxError at line {exc.lineno}: {exc.msg}")
        funcs: List[str] = []
        classes: List[str] = []
        imports: List[str] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs.append(node.name)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)
            elif isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        return ToolResult(
            self.spec.name,
            True,
            output={"functions": funcs, "classes": classes, "imports": sorted(set(imports))},
            verified=True,
        )


class StructuredDataTool(BaseTool):
    """Computes summary statistics on numeric arrays or validates JSON payloads."""

    def __init__(self) -> None:
        self.spec = ToolSpec(
            name="structured_data",
            description="Compute statistics for numeric series or parse structured JSON data",
            input_schema={"values": "list[number]|optional"},
            output_schema={"count": "int"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.ANALYZE,
            limitations=["In-memory datasets only"],
            capabilities=["data analysis", "statistics", "json parse", "metrics calculation"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        if "json_text" in params:
            try:
                parsed = json.loads(str(params["json_text"]))
                return ToolResult(
                    self.spec.name,
                    True,
                    output={"count": len(parsed) if hasattr(parsed, "__len__") else 1, "parsed": parsed},
                    verified=True,
                )
            except json.JSONDecodeError as exc:
                return ToolResult(self.spec.name, False, error=f"Invalid JSON: {exc}")

        raw_vals = params.get("values")
        if not isinstance(raw_vals, list) or not raw_vals:
            return ToolResult(self.spec.name, False, error="Provide non-empty 'values' list or 'json_text'")
        try:
            nums = [float(v) for v in raw_vals if not isinstance(v, bool)]
            if len(nums) != len(raw_vals):
                return ToolResult(self.spec.name, False, error="All 'values' entries must be numeric (not bool).")
        except (TypeError, ValueError) as exc:
            return ToolResult(self.spec.name, False, error=f"All 'values' entries must be numeric: {exc}")
        out: Dict[str, Any] = {
            "count": len(nums),
            "min": min(nums),
            "max": max(nums),
            "sum": sum(nums),
            "mean": statistics.fmean(nums),
            "median": statistics.median(nums),
            "stdev": statistics.stdev(nums) if len(nums) >= 2 else 0.0,
        }
        return ToolResult(self.spec.name, True, output=out, verified=True)


class EnvironmentProbeTool(BaseTool):
    """Probes real host OS, Python runtime, and CLI binaries."""

    def __init__(self) -> None:
        self.spec = ToolSpec(
            name="environment_probe",
            description="Probe OS, Python version, and installed CLI binaries",
            input_schema={},
            output_schema={"os": "str", "python_version": "str", "binaries": "dict"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.READ_WORKSPACE,
            limitations=["Checks PATH executables only"],
            capabilities=["probe environment", "os check", "tool availability"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        targets = params.get("binaries", ["python", "git", "node", "pytest"])
        binaries = {str(b): shutil.which(str(b)) is not None for b in targets}
        return ToolResult(
            self.spec.name,
            True,
            output={
                "os": platform.system(),
                "python_version": platform.python_version(),
                "executable": sys.executable,
                "binaries": binaries,
            },
            verified=True,
        )


class ArtifactWriterTool(BaseTool):
    """Writes documentation or generated code artifacts strictly inside workspace root."""

    def __init__(self, workspace_root: Path) -> None:
        self._root = Path(workspace_root).resolve()
        self.spec = ToolSpec(
            name="artifact_writer",
            description="Write file artifacts strictly inside workspace root",
            input_schema={"relative_path": "str", "content": "str"},
            output_schema={"path": "str", "bytes_written": "int"},
            safety_class=ToolSafetyClass.WORKSPACE_SCOPED,
            action_category=ActionCategory.WRITE_WORKSPACE,
            limitations=["Cannot write outside workspace root"],
            capabilities=["write artifact", "generate file", "save output"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        rel_path = str(params.get("relative_path", "")).strip()
        if not rel_path:
            return ToolResult(self.spec.name, False, error="Missing 'relative_path'")
        target = (self._root / rel_path).resolve()
        if self._root not in target.parents:
            return ToolResult(self.spec.name, False, error="Write target escapes workspace root")
        content = str(params.get("content", ""))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return ToolResult(
            self.spec.name,
            True,
            output={"path": str(target), "bytes_written": len(content.encode("utf-8"))},
            verified=target.exists(),
        )


class TestRunnerTool(BaseTool):
    """Runs Python unittest discovery safely in a target directory inside workspace."""

    def __init__(self, workspace_root: Path) -> None:
        self._root = Path(workspace_root).resolve()
        self.spec = ToolSpec(
            name="test_runner",
            description="Execute Python unittest suite for verification",
            input_schema={"test_dir": "str"},
            output_schema={"passed": "bool", "returncode": "int"},
            safety_class=ToolSafetyClass.READ_ONLY,
            action_category=ActionCategory.RUN_LOCAL_TESTS,
            limitations=["Supports Python unittest suites only"],
            capabilities=["run unit tests", "verify code", "test suite"],
        )

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        test_dir = str(params.get("test_dir", "tests"))
        target = (self._root / test_dir).resolve()
        if target != self._root and self._root not in target.parents:
            return ToolResult(self.spec.name, False, error="Test directory escapes workspace root")
        if not target.exists():
            return ToolResult(self.spec.name, False, error=f"Test directory not found: {target}")
        safe_env = {
            k: os.environ[k]
            for k in ("PATH", "SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG")
            if k in os.environ
        }
        try:
            proc = subprocess.run(
                [sys.executable, "-E", "-s", "-m", "unittest", "discover", "-s", str(target), "-v"],
                cwd=str(self._root),
                env=safe_env,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                self.spec.name,
                False,
                output={"passed": False, "returncode": -1},
                error="Test execution timed out after 30s.",
                verified=True,
            )
        return ToolResult(
            self.spec.name,
            proc.returncode == 0,
            output={
                "passed": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
            },
            error=None if proc.returncode == 0 else proc.stderr[-500:],
            verified=True,
        )
