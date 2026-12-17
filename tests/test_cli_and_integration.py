# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import ast
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from zero_skills.cli import main as cli_main
import core_decision_engine
import memory as root_memory
import zero_skills


class TestCliCompatibilityAndArchitectureRules(unittest.TestCase):
    def test_one_way_architectural_dependency_hierarchy(self):
        """Enforce Section 12 strict one-way dependency DAG via AST import inspection."""
        layer_rank = {
            "core": 0,
            "memory": 1,
            "tools": 2,
            "dimensions": 2,
            "skills": 3,
            "cognitive": 4,
            "learning": 5,
            "platform": 6,
            "evaluation": 7,
            "cli": 8,
        }
        pkg_root = Path(__file__).resolve().parents[1] / "zero_skills"
        for py_file in pkg_root.rglob("*.py"):
            rel = py_file.relative_to(pkg_root)
            top = rel.parts[0].removesuffix(".py")
            if top in ("__init__", "__main__"):
                continue
            src_rank = layer_rank[top]
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                imported = None
                if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("zero_skills."):
                    imported = node.module.split(".")[1]
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("zero_skills."):
                            imported = alias.name.split(".")[1]
                if imported and imported in layer_rank:
                    # dimensions and tools are peer Layer 2 modules and must not cross-import
                    if top in ("tools", "dimensions") and imported in ("tools", "dimensions") and top != imported:
                        self.fail(f"Peer dependency violation: {rel} imports zero_skills.{imported}")
                    self.assertLessEqual(
                        layer_rank[imported],
                        src_rank,
                        f"Dependency violation: {rel} (rank {src_rank}) imports zero_skills.{imported} (rank {layer_rank[imported]})",
                    )

    def test_root_compatibility_modules_export_real_classes(self):
        self.assertTrue(hasattr(core_decision_engine, "DecisionEngine"))
        self.assertTrue(hasattr(root_memory, "MemoryManager"))
        self.assertTrue(hasattr(zero_skills, "__version__"))

    def test_cli_commands_run_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["--workspace", tmp, "skills"])
            self.assertEqual(rc, 0)
            skills_list = json.loads(buf.getvalue())
            self.assertEqual(len(skills_list), 9)
            self.assertIn("security-and-sandbox-audit", {s["name"] for s in skills_list})
            # Read-only commands must not materialize .zero_state/memory.sqlite in clean workspaces
            self.assertFalse((ws / ".zero_state").exists())

            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                rc3 = cli_main(["--workspace", tmp, "export-skills"])
            self.assertEqual(rc3, 0)
            exp_out = json.loads(buf3.getvalue())
            self.assertEqual(exp_out["exported_count"], 9)
            self.assertFalse((ws / ".zero_state").exists())

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["--workspace", tmp, "run", "Calculate 7 * 9"])
            self.assertEqual(rc2, 0)
            run_out = json.loads(buf2.getvalue())
            self.assertIn("63", run_out["response"])
            self.assertTrue(run_out["execution_verified"])

            buf_ctx = io.StringIO()
            with redirect_stdout(buf_ctx):
                rc_ctx = cli_main(
                    [
                        "--workspace",
                        tmp,
                        "run",
                        "Run security audit on Python code",
                        "--context",
                        json.dumps({"code": "import os\nos.system('id')\n"}),
                    ]
                )
            self.assertEqual(rc_ctx, 0)
            ctx_out = json.loads(buf_ctx.getvalue())
            self.assertIn("security-and-sandbox-audit", ctx_out["skills_executed"])

            buf_bad = io.StringIO()
            with redirect_stdout(buf_bad):
                rc_bad = cli_main(["--workspace", tmp, "run", "hello", "--context", "{not-json"])
            self.assertEqual(rc_bad, 2)


if __name__ == "__main__":
    unittest.main()
