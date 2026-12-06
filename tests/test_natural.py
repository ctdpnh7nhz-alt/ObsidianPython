import io
import unittest
from contextlib import redirect_stdout

from obsidian_natural import NaturalSyntaxError, translate
from obsidian_intelligence import analyze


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
            exec(compile(result.python, "demo.obs", "exec"), {})
        self.assertEqual(output.getvalue(), "Hello Ana\nagain\nagain\n")

    def test_translation_rejects_ambiguous_code(self):
        for source in ("do something cool\n", "repeat 2:\nshow 1\n", "end\n", "return 1\n", "function x(a,a):\nend\n"):
            with self.subTest(source=source), self.assertRaises(NaturalSyntaxError):
                translate(source, "bad.obs")

    def test_ast_analysis_is_non_executing(self):
        source = "def work():\n    return 3\n    print('never')\ndef work(): pass\nwhile True: print('loop')\n"
        findings = analyze(source)
        self.assertEqual({f.code for f in findings}, {"A201", "A202", "A203"})


if __name__ == "__main__":
    unittest.main()
