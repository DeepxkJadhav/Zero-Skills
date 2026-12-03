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
        pkg_root = Path("c:/Zero/zero_skills")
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
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["--workspace", tmp, "skills"])
            self.assertEqual(rc, 0)
            skills_list = json.loads(buf.getvalue())
            self.assertGreaterEqual(len(skills_list), 8)

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["--workspace", tmp, "run", "Calculate 7 * 9"])
            self.assertEqual(rc2, 0)
            run_out = json.loads(buf2.getvalue())
            self.assertIn("63", run_out["response"])

            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                rc3 = cli_main(["--workspace", tmp, "export-skills"])
            self.assertEqual(rc3, 0)
            exp_out = json.loads(buf3.getvalue())
            self.assertGreaterEqual(exp_out["exported_count"], 8)


if __name__ == "__main__":
    unittest.main()
