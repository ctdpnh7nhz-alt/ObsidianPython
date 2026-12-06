import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from obsidian_natural import NaturalSyntaxError, translate
from obsidian_intelligence import analyze, analyze_project


class NaturalTests(unittest.TestCase):
    def test_translation_and_source_map(self):
        source = ('function greet(name):\n'
                  'return "Hello " + name\nend\n'
                  'let message = greet("Ana")\n'
                  'if message == "Hello Ana":\n'
                  'show message\nelse:\nshow "bad"\nend\n'
                  'repeat 2:\nshow "again"\nend\n')
        result = translate(source, "demo.obs")
        self.assertIn("for _obs_repeat_10 in range(2)", result.python)
        self.assertEqual(result.origin(2), (1, "function greet(name):"))
        output = io.StringIO()
        with redirect_stdout(output):
            exec(compile(result.python, "demo.obs", "exec"), {})  # obsidian: allow A206 - testing generated code
        self.assertEqual(output.getvalue(), "Hello Ana\nagain\nagain\n")

    def test_translation_rejects_ambiguous_code(self):
        for source in ("do something cool\n", "repeat 2:\nshow 1\n", "end\n", "return 1\n",
                       "stop\n", "skip\n", "function x(a,a):\nend\n"):
            with self.subTest(source=source), self.assertRaises(NaturalSyntaxError):
                translate(source, "bad.obs")
        with self.assertRaisesRegex(NaturalSyntaxError, "not defined"):
            translate("show missing_name\n", "undefined.obs")

    def test_function_parameters_and_later_globals_are_valid(self):
        source = ("function greet(name):\nreturn prefix + name\nend\n"
                  "let prefix = \"Hello \"\nshow greet(\"Ana\")\n")
        result = translate(source, "scope.obs")
        self.assertIn("return prefix + name", result.python)
        result = translate("let squares = [x * x for x in range(3)]\nshow squares\n", "comprehension.obs")
        self.assertIn("[x * x for x in range(3)]", result.python)

    def test_for_while_stop_and_skip(self):
        source = ("for number in [1, 2, 3]:\n"
                  "if number == 2:\nskip\nend\nshow number\nend\n"
                  "let count = 0\nwhile True:\nlet count = count + 1\n"
                  "if count == 2:\nstop\nend\nend\nshow count\n")
        result = translate(source, "loops.obs")
        output = io.StringIO()
        with redirect_stdout(output):
            exec(compile(result.python, "loops.obs", "exec"), {})  # obsidian: allow A206 - testing generated code
        self.assertEqual(output.getvalue(), "1\n3\n2\n")

    def test_ast_analysis_is_non_executing(self):
        source = "def work():\n    return 3\n    print('never')\ndef work(): pass\nwhile True: print('loop')\n"
        findings = analyze(source)
        self.assertEqual({f.code for f in findings}, {"A201", "A202", "A203"})

    def test_static_safety_and_quality_rules(self):
        source = ("import os\nimport subprocess\n"
                  "def risky(items=[]):\n"
                  "    unused = 3\n"
                  "    open('data.txt')\n"
                  "    eval('1 + 1')\n"
                  "    subprocess.run('hello', shell=True)\n"
                  "    try:\n        pass\n    except:\n        pass\n"
                  "data = {'x': 1, 'x': 2}\n")
        codes = {item.code for item in analyze(source, "demo.py")}
        self.assertTrue({"A204", "A205", "A206", "A207", "A208", "A209", "A210", "A211"} <= codes)

    def test_narrow_rule_suppression(self):
        source = "eval('trusted')  # obsidian: allow A206 - reviewed fixture\nopen('still-reported')\n"
        self.assertEqual({item.code for item in analyze(source)}, {"A208"})

    def test_import_and_closure_use_propagates_to_parent_scope(self):
        source = ("import os\n"
                  "def outer():\n"
                  "    value = 3\n"
                  "    def inner():\n"
                  "        return os.name, value\n"
                  "    return inner\n")
        findings = analyze(source)
        unused = [item.message for item in findings if item.code in {"A204", "A205"}]
        self.assertFalse(any("'os'" in message or "'value'" in message for message in unused))
        exported = analyze("from tools import helper\n__all__ = ['helper']\n")
        self.assertNotIn("A204", {item.code for item in exported})

    def test_project_cycle_and_no_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.py").write_text("import b\nraise RuntimeError('must not run')\n")
            (root / "b.py").write_text("import a\n")
            findings = analyze_project(root)
        self.assertIn("A212", {item.code for item in findings})

    def test_package_directory_with_top_level_init(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "__init__.py").write_text("from .tool import run\n")
            (root / "tool.py").write_text("def run():\n    return 1\n")
            findings = analyze_project(root)
        self.assertIsInstance(findings, list)


if __name__ == "__main__":
    unittest.main()
