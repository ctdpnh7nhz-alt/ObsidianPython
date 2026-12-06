import json
import os
import sqlite3
import subprocess
import tempfile
import unittest
from urllib.error import HTTPError

from obsidian_explain import explain, format_explanation, register_rule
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
                    exec(compile(file.read(), path, "exec"), {})  # obsidian: allow A206 - deliberate test fixture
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

    def test_network_data_database_and_process_rules(self):
        cases = [
            (json.JSONDecodeError("bad", "{]", 1), "E1103"),
            (sqlite3.OperationalError("no such table"), "E1104"),
            (subprocess.CalledProcessError(7, ["demo"]), "E1105"),
            (HTTPError("https://example.test", 404, "missing", {}, None), "E1108"),
            (ConnectionError("offline"), "E1101"),
            (TimeoutError("slow"), "E1102"),
        ]
        for error, code in cases:
            with self.subTest(error=type(error).__name__):
                self.assertEqual(explain(error)["code"], code)
        cases[3][0].close()

    def test_attribute_typo_and_integer_context(self):
        try:
            "hello".uppre()
        except AttributeError as error:
            info = explain(error)
        self.assertIn("upper", info["fixes"][0])
        try:
            int("nope")
        except ValueError as error:
            info = explain(error)
        self.assertIn("whole number", info["message"])

    def test_extension_rule_and_direct_report_redaction(self):
        class DemoError(Exception):
            pass

        register_rule(DemoError, "E1901", "A demo failed.", "Check the demo input.")
        self.assertEqual(explain(DemoError("token=super-secret-value"))["code"], "E1901")
        self.assertNotIn("super-secret-value", explain(DemoError("token=super-secret-value"))["original"])
        with self.assertRaises(ValueError):
            register_rule(DemoError, "E1902", "Again.", "Again.")

    def test_spanish_explanation(self):
        try:
            1 / 0
        except ZeroDivisionError as error:
            message = format_explanation(error, locale="es")
        self.assertIn("Línea:", message)
        self.assertIn("dividir entre cero", message)
        self.assertIn("Posibles soluciones:", message)


if __name__ == "__main__":
    unittest.main()
