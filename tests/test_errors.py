import os
import tempfile
import unittest

from obsidian_explain import explain, format_explanation
from obsidian_explain.core import redact


class ErrorTests(unittest.TestCase):
    def test_all_required_families(self):
        cases = [SyntaxError("invalid syntax"), IndentationError("unexpected indent"),
                 NameError("name 'oops' is not defined"), TypeError("wrong type"),
                 ValueError("bad value"), IndexError("out of range"), KeyError("missing"),
                 AttributeError("no attr"), ModuleNotFoundError("missing module"),
                 ImportError("missing name"), ZeroDivisionError("division by zero"),
                 FileNotFoundError("missing"), PermissionError("denied"),
                 RecursionError("too deep"), UnicodeDecodeError("utf8", b"\xff", 0, 1, "invalid"),
                 MemoryError(), AssertionError(), OverflowError("large")]
        for error in cases:
            with self.subTest(error=type(error).__name__):
                result = explain(error)
                self.assertTrue(result["code"].startswith("E10"))
                self.assertIn(type(error).__name__, result["original"])
                self.assertTrue(result["fixes"])

    def test_type_error_does_not_assume_int_conversion_is_safe(self):
        try:
            10 + "five"
        except TypeError as error:
            result = explain(error)
        self.assertIn("number to text", result["message"])
        self.assertIn("if it holds a number", result["fixes"][0])

    def test_location_and_standard_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "main.py")
            with open(path, "w", encoding="utf-8") as file:
                file.write("x = 10 + '5'\n")
            try:
                with open(path, encoding="utf-8") as file:
                    exec(compile(file.read(), path, "exec"), {})
            except TypeError as error:
                info = explain(error, path)
                message = format_explanation(error, path, True)
            self.assertEqual(info["line"], 1)
            self.assertEqual(info["source"], "x = 10 + '5'")
            self.assertIn("Standard Python traceback:", message)
            self.assertNotIn("obsidian_cli/__main__.py", message)
            self.assertIn("^", message)

    def test_syntax_error_has_line_and_source(self):
        path = "test_syntax.py"
        try:
            compile("print(\"hello\"\n", path, "exec")
        except SyntaxError as error:
            info = explain(error, path)
        self.assertEqual(info["line"], 1)
        self.assertIn("print", info["source"])

    def test_error_output_redacts_common_secrets_including_traceback(self):
        value = 'api_key = "not-for-the-log"\npassword: very-secret\nAuthorization: Bearer abc123456\n'
        safe = redact(value)
        for secret in ("not-for-the-log", "very-secret", "abc123456"):
            self.assertNotIn(secret, safe)
        try:
            raise ValueError("password: secret-demo-value")
        except ValueError as error:
            message = format_explanation(error, show_traceback=True)
        self.assertNotIn("secret-demo-value", message)


if __name__ == "__main__":
    unittest.main()
