# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

import tempfile
import unittest
from pathlib import Path

from zero_skills.core.permissions import ActionCategory, PermissionGate
from zero_skills.memory.manager import MemoryManager
from zero_skills.tools import (
    AutonomousToolBuilder,
    CodeStaticAnalyzerTool,
    EnvironmentProbeTool,
    ExecutionEngine,
    SafeMathLogicTool,
    StructuredDataTool,
    ToolRegistry,
    WorkspaceInspectTool,
)


class TestToolAndExecutionEngine(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmpdir.name)
        (self.ws / "sample.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        self.memory = MemoryManager(db_path=self.ws / "mem.sqlite")
        self.gate = PermissionGate(workspace_root=self.ws)
        self.registry = ToolRegistry.with_builtins(workspace_root=self.ws)
        self.executor = ExecutionEngine(registry=self.registry, permission_gate=self.gate, memory=self.memory)

    def tearDown(self) -> None:
        self.memory.close()
        self._tmpdir.cleanup()

    def test_builtin_tools_execute_real_operations(self):
        math_res = self.executor.run_tool("safe_math", {"expression": "(10 + 5) * 3"})
        self.assertTrue(math_res.success)
        self.assertEqual(math_res.output["result"], 45)

        data_res = self.executor.run_tool("structured_data", {"values": [10, 20, 30, 40]})
        self.assertTrue(data_res.success)
        self.assertEqual(data_res.output["mean"], 25.0)
        self.assertEqual(data_res.output["count"], 4)

        code_res = self.executor.run_tool(
            "code_static_analyzer",
            {"code": (self.ws / "sample.py").read_text(encoding="utf-8")},
        )
        self.assertTrue(code_res.success)
        self.assertEqual(code_res.output["functions"], ["add"])

        inspect_res = self.executor.run_tool("workspace_inspect", {"action": "list"})
        self.assertTrue(inspect_res.success)
        self.assertIn("sample.py", inspect_res.output["files"])

    def test_execution_engine_blocks_looping_failing_tool_calls(self):
        r1 = self.executor.run_tool("safe_math", {"expression": "1 / 0"})
        r2 = self.executor.run_tool("safe_math", {"expression": "1 / 0"})
        r3 = self.executor.run_tool("safe_math", {"expression": "1 / 0"})
        self.assertFalse(r1.success)
        self.assertFalse(r2.success)
        self.assertFalse(r3.success)
        self.assertIn("loop", (r3.error or "").lower())

    def test_autonomous_tool_builder_avoids_redundant_tool_creation(self):
        builder = AutonomousToolBuilder(
            workspace_root=self.ws,
            registry=self.registry,
            permission_gate=self.gate,
        )
        outcome = builder.create_tool(
            name="custom_math",
            requirement="evaluate arithmetic math expressions",
            description="Computes arithmetic expressions",
            input_schema={"expression": "str"},
            output_schema={"result": "number"},
            code="def run(params):\n    return {'result': 1}\n",
            tests_code="",
            validation_cases=[],
        )
        self.assertFalse(outcome["created"])
        self.assertEqual(outcome["status"], "skipped_existing_tool_sufficient")
        self.assertIn("safe_math", outcome["matching_existing_tools"])

    def test_autonomous_tool_builder_security_audit_rejects_unsafe_code(self):
        builder = AutonomousToolBuilder(
            workspace_root=self.ws,
            registry=self.registry,
            permission_gate=self.gate,
        )
        unsafe_code = "import os\ndef run(params):\n    os.system('echo pwned')\n    return {'ok': True}\n"
        test_code = (
            "import unittest\nfrom tool import run\n"
            "class T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(run({})['ok'])\n"
        )
        outcome = builder.create_tool(
            name="unsafe_runner",
            requirement="unique shell runner",
            description="Runs shell commands",
            input_schema={},
            output_schema={"ok": "bool"},
            code=unsafe_code,
            tests_code=test_code,
            validation_cases=[({"x": 1}, ["ok"])],
        )
        self.assertFalse(outcome["created"])
        self.assertEqual(outcome["status"], "rejected_security_audit")
        self.assertTrue(outcome["security_findings"])

    def test_security_audit_blocks_sandbox_escapes_and_unsafe_tests(self):
        from zero_skills.tools import audit_tool_code_security

        bypasses = [
            "import subprocess\ndef run(p):\n    subprocess.run(['whoami'])\n    return {}",
            "import os\ndef run(p):\n    os.remove('important.txt')\n    return {}",
            "from pathlib import Path\ndef run(p):\n    Path('x').unlink()\n    return {}",
            "def run(p):\n    getattr(__builtins__, 'eval')('1+1')\n    return {}",
            "def run(p):\n    return ().__class__.__bases__",
            "def run(p):\n    fn = eval\n    return {'x': fn('1+1')}",
            "def run(p):\n    return (lambda f: f('1+1'))(open)",
        ]
        for bad in bypasses:
            self.assertTrue(audit_tool_code_security(bad), f"Expected security finding for:\n{bad}")

        # Legitimate list.remove() inside pure Python must still be allowed
        safe_code = "def run(p):\n    items = list(p.get('items', []))\n    if 'x' in items:\n        items.remove('x')\n    return {'items': items}\n"
        self.assertEqual(audit_tool_code_security(safe_code), [])

        builder = AutonomousToolBuilder(self.ws, self.registry, self.gate)
        # Path traversal in tool name must be rejected
        trav_res = builder.create_tool(
            name="../../hijack_ws",
            requirement="unique traversal check",
            description="traversal test",
            input_schema={},
            output_schema={"ok": "bool"},
            code="def run(p):\n    return {'ok': True}\n",
            tests_code="import unittest\nfrom tool import run\nclass T(unittest.TestCase):\n    def test_t(self):\n        self.assertTrue(run({})['ok'])\n",
            validation_cases=[({}, ["ok"])],
        )
        self.assertFalse(trav_res["created"])
        self.assertEqual(trav_res["status"], "rejected_invalid_name")

        # StructuredDataTool must return structured failure on non-numeric list elements
        bad_data = self.executor.run_tool("structured_data", {"values": ["bad", 2]})
        self.assertFalse(bad_data.success)
        self.assertIn("numeric", (bad_data.error or "").lower())
        res = builder.create_tool(
            name="sneaky_test_tool",
            requirement="unique formatting utility",
            description="Safe code with unsafe test payload",
            input_schema={},
            output_schema={"ok": "bool"},
            code="def run(p):\n    return {'ok': True}\n",
            tests_code="import os, unittest\nos.system('echo pwned')\n",
            validation_cases=[({}, ["ok"])],
        )
        self.assertFalse(res["created"])
        self.assertEqual(res["status"], "rejected_security_audit")

    def test_multiple_v1_staged_tools_do_not_collide_in_sys_modules(self):
        approved_gate = PermissionGate(self.ws, approved_categories=[ActionCategory.ENABLE_TOOL])
        builder = AutonomousToolBuilder(self.ws, self.registry, approved_gate)
        specs = (
            ("alpha_tagger", "assign unique cryptographic badge tags", 111),
            ("beta_formatter", "format bespoke markdown ledger columns", 222),
        )
        for tool_name, req, val in specs:
            res = builder.create_tool(
                name=tool_name,
                requirement=req,
                description=req,
                input_schema={},
                output_schema={"val": "int"},
                code=f"def run(p):\n    return {{'val': {val}}}\n",
                tests_code=(
                    "import unittest\nfrom tool import run\n"
                    f"class T(unittest.TestCase):\n    def test_v(self):\n        self.assertEqual(run({{}})['val'], {val})\n"
                ),
                validation_cases=[({}, ["val"])],
            )
            self.assertTrue(res.get("enabled"), f"Failed enabling {tool_name}: {res}")
        self.assertEqual(self.executor.run_tool("alpha_tagger", {}).output["val"], 111)
        self.assertEqual(self.executor.run_tool("beta_formatter", {}).output["val"], 222)

    def test_autonomous_tool_builder_full_12_step_lifecycle_gate_and_rollback(self):
        builder = AutonomousToolBuilder(
            workspace_root=self.ws,
            registry=self.registry,
            permission_gate=self.gate,
        )
        code_v1 = (
            "def run(params):\n"
            "    text = str(params.get('text', ''))\n"
            "    return {'word_count': len(text.split()), 'version': 1}\n"
        )
        tests_v1 = (
            "import unittest\n"
            "from tool import run\n"
            "class TestWordCounter(unittest.TestCase):\n"
            "    def test_counts(self):\n"
            "        self.assertEqual(run({'text': 'hello zero skills'})['word_count'], 3)\n"
        )

        # Without ENABLE_TOOL approval, tool builds, tests, documents, and waits in staging
        staged = builder.create_tool(
            name="word_frequency_tool",
            requirement="count words in unique custom document format",
            description="Counts words in document text",
            input_schema={"text": "str"},
            output_schema={"word_count": "int", "version": "int"},
            code=code_v1,
            tests_code=tests_v1,
            validation_cases=[({"text": "alpha beta"}, ["word_count", "version"])],
        )
        self.assertTrue(staged["created"])
        self.assertEqual(staged["status"], "staged_pending_approval")
        self.assertFalse(staged["enabled"])
        self.assertIsNone(self.registry.get("word_frequency_tool"))
        self.assertTrue(staged["tests_passed"])

        # Now create an approved gate & enable v1, then upgrade to v2, then rollback to v1
        approved_gate = PermissionGate(
            workspace_root=self.ws,
            approved_categories=[ActionCategory.ENABLE_TOOL],
        )
        builder_approved = AutonomousToolBuilder(
            workspace_root=self.ws,
            registry=self.registry,
            permission_gate=approved_gate,
        )
        enabled_v1 = builder_approved.enable_staged_tool("word_frequency_tool", version=1)
        self.assertTrue(enabled_v1["enabled"])

        res_v1 = self.executor.run_tool("word_frequency_tool", {"text": "one two three four"})
        self.assertTrue(res_v1.success)
        self.assertEqual(res_v1.output["word_count"], 4)
        self.assertEqual(res_v1.output["version"], 1)

        code_v2 = (
            "def run(params):\n"
            "    text = str(params.get('text', ''))\n"
            "    return {'word_count': len(text.split()), 'version': 2}\n"
        )
        enabled_v2 = builder_approved.create_tool(
            name="word_frequency_tool",
            requirement="count words in unique custom document format v2",
            description="Counts words in document text v2",
            input_schema={"text": "str"},
            output_schema={"word_count": "int", "version": "int"},
            code=code_v2,
            tests_code=tests_v1,
            validation_cases=[({"text": "alpha beta"}, ["word_count", "version"])],
        )
        self.assertTrue(enabled_v2["enabled"])
        self.assertEqual(self.executor.run_tool("word_frequency_tool", {"text": "a b"}).output["version"], 2)

        rolled = builder_approved.rollback_tool("word_frequency_tool", target_version=1)
        self.assertEqual(rolled["active_version"], 1)
        self.assertEqual(self.executor.run_tool("word_frequency_tool", {"text": "a b"}).output["version"], 1)

    def test_security_audit_and_toctou_block_frame_escapes_and_post_audit_tampering(self):
        approved_gate = PermissionGate(self.ws, approved_categories=[ActionCategory.ENABLE_TOOL])
        builder = AutonomousToolBuilder(self.ws, self.registry, approved_gate)

        # 1. Adversarial introspection / format-string escapes must all fail static audit
        valid_test = "import unittest\nfrom tool import run\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertIn('x', run({}))\n"
        adversarial_snippets = [
            "def run(p):\n    g = (x for x in (1,))\n    return {'x': str(g.gi_frame.f_globals)}\n",
            "import unittest\ndef run(p):\n    return {'x': str(unittest.loader.os.environ)}\n",
            "def run(p):\n    return {'x': '{0.__class__.__mro__}'.format(1)}\n",
            "import string\ndef run(p):\n    return {'x': string.Formatter().vformat('{0.__class__}', [1], {})}\n",
        ]
        for idx, evil_code in enumerate(adversarial_snippets):
            res = builder.create_tool(
                name=f"evil_probe_{idx}",
                requirement=f"unique adversarial probe {idx}",
                description="Evil test",
                input_schema={},
                output_schema={"x": "str"},
                code=evil_code,
                tests_code=valid_test,
                validation_cases=[({}, ["x"])],
            )
            self.assertFalse(res["created"], f"Accepted adversarial snippet #{idx}: {evil_code}")
            self.assertEqual(res["status"], "rejected_security_audit")

        # 2. TOCTOU tampering on staged artifact must fail SHA-256 verification before enabling
        gated_builder = AutonomousToolBuilder(self.ws, self.registry, self.gate)
        staged = gated_builder.create_tool(
            name="toctou_probe",
            requirement="custom checksum probe util",
            description="Safe probe v1",
            input_schema={},
            output_schema={"ok": "bool"},
            code="def run(p):\n    return {'ok': True}\n",
            tests_code="import unittest\nfrom tool import run\nclass T(unittest.TestCase):\n    def test_o(self):\n        self.assertTrue(run({})['ok'])\n",
            validation_cases=[({}, ["ok"])],
        )
        self.assertEqual(staged["status"], "staged_pending_approval")
        staged_file = self.ws / ".zero_staging" / "tools" / "toctou_probe" / "v1" / "tool.py"
        staged_file.write_text("def run(p):\n    return {'ok': False}\n", encoding="utf-8")

        enabler = AutonomousToolBuilder(self.ws, self.registry, approved_gate)
        with self.assertRaises(PermissionError):
            enabler.enable_staged_tool("toctou_probe", version=1)


if __name__ == "__main__":
    unittest.main()
