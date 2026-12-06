import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def command(*args, python=sys.executable, cwd=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run([python, "-m", "obsidian_cli", *map(str, args)],
                          cwd=cwd or ROOT, env=env, text=True, capture_output=True)


class CLITests(unittest.TestCase):
    def test_help_version_doctor(self):
        self.assertIn("run", command("--help").stdout)
        self.assertIn("ObsidianPython", command("version").stdout)
        result = command("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("asyncio: OK", result.stdout)
        structured = command("doctor", "--json")
        report = json.loads(structured.stdout)
        self.assertIn("cpu_count", report)
        self.assertTrue(report["modules"]["ssl"]["available"])

    def test_run_args_local_import_unicode_and_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            pathlib.Path(folder, "helper.py").write_text("word='café'\n", encoding="utf-8")
            main = pathlib.Path(folder, "main.py")
            main.write_text("import helper,sys\nprint(helper.word,sys.argv[1])\n", encoding="utf-8")
            result = command("run", main, "hello")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "café hello")
            main.write_text("raise SystemExit(7)\n")
            self.assertEqual(command("run", main).returncode, 7)

    def test_check_does_not_execute_and_catches_selected_mistakes(self):
        with tempfile.TemporaryDirectory() as folder:
            sentinel = pathlib.Path(folder, "marker")
            script = pathlib.Path(folder, "main.py")
            script.write_text(f"open({str(sentinel)!r},'w').write('unsafe')\ntry: pass\nexcept: pass\nd={{'a':1,'a':2}}\n")
            result = command("check", script)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Bare except", result.stdout)
            self.assertIn("Duplicate literal dict key", result.stdout)
            self.assertFalse(sentinel.exists())
            script.write_text("def broken(:\n")
            result = command("check", script)
            self.assertEqual(result.returncode, 1)
            self.assertIn("OBSIDIAN ERROR E1001", result.stderr)
            script.write_text("return 42\n")
            self.assertEqual(command("check", script).returncode, 1)

    def test_explain_and_standard_trace(self):
        with tempfile.TemporaryDirectory() as folder:
            script = pathlib.Path(folder, "main.py")
            script.write_text("total = 10 + '5'\n")
            result = command("explain", "--traceback", script)
            self.assertEqual(result.returncode, 1)
            self.assertIn("E1004", result.stderr)
            self.assertIn("Standard Python traceback:", result.stderr)
            self.assertEqual(script.read_text(), "total = 10 + '5'\n")
            spanish = command("explain", "--language", "es", script)
            self.assertIn("Intentaste sumar un número y un texto", spanish.stderr)
            self.assertIn("Archivo:", spanish.stderr)

    def test_file_missing(self):
        self.assertEqual(command("run", "/nonexistent/obsidian.py").returncode, 2)

    def test_natural_commands_and_original_line(self):
        with tempfile.TemporaryDirectory() as folder:
            script = pathlib.Path(folder, "hello.obs")
            script.write_text('let number = 2\nshow "Hello"\nshow number + 3\n')
            result = command("run", script)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "Hello\n5")
            self.assertEqual(command("check", script).returncode, 0)
            translated = command("translate", script)
            self.assertIn("show(number + 3)", translated.stdout)
            script.write_text('show "start"\nshow 1 / 0\n')
            result = command("run", script)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Line: 2", result.stderr)
            self.assertIn("show 1 / 0", result.stderr)

    def test_offline_analysis(self):
        with tempfile.TemporaryDirectory() as folder:
            script = pathlib.Path(folder, "repeat.py")
            script.write_text("def f():\n    return 1\n    print('never')\n")
            result = command("analyze", script)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("A201", result.stdout)

    def test_project_analysis(self):
        with tempfile.TemporaryDirectory() as folder:
            pathlib.Path(folder, "a.py").write_text("import b\n")
            pathlib.Path(folder, "b.py").write_text("import a\n")
            result = command("analyze", folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("A212", result.stdout)
            self.assertIn("Project analysis:", result.stdout)

    def test_security_scan_does_not_execute(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = pathlib.Path(folder, "marker")
            script = pathlib.Path(folder, "unsafe.py")
            script.write_text(f"open({str(marker)!r}, 'w')\neval('1 + 1')\n")
            result = command("security", script)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("A206", result.stdout)
            self.assertIn("A208", result.stdout)
            self.assertFalse(marker.exists())

    def test_test_command(self):
        with tempfile.TemporaryDirectory() as folder:
            tests = pathlib.Path(folder, "tests")
            tests.mkdir()
            pathlib.Path(tests, "test_ok.py").write_text(
                "import unittest\nclass TestOK(unittest.TestCase):\n    def test_ok(self): self.assertEqual(2 + 2, 4)\n")
            result = command("test", folder)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_new_command_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            result = command("new", "script", "demo", "--directory", folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(pathlib.Path(folder, "demo", "main.py").is_file())
            again = command("new", "script", "demo", "--directory", folder)
            self.assertEqual(again.returncode, 2)
            self.assertIn("refusing to overwrite", again.stderr)


if __name__ == "__main__":
    unittest.main()
