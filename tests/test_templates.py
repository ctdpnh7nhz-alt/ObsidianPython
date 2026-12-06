import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from obsidian_templates import create_project, template_names


ROOT = Path(__file__).resolve().parents[1]


class TemplateTests(unittest.TestCase):
    def test_every_advertised_template_runs_its_tests(self):
        with tempfile.TemporaryDirectory() as folder:
            for kind in template_names():
                with self.subTest(template=kind):
                    result = create_project(kind, f"demo-{kind}", directory=folder)
                    project = Path(result["directory"])
                    env = os.environ.copy()
                    env["PYTHONPATH"] = str(ROOT)
                    completed = subprocess.run(
                        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
                        cwd=project, env=env, text=True, capture_output=True)
                    self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_generator_refuses_invalid_or_existing_destinations(self):
        with tempfile.TemporaryDirectory() as folder:
            create_project("script", "demo", directory=folder)
            with self.assertRaises(FileExistsError):
                create_project("script", "demo", directory=folder)
            with self.assertRaises(ValueError):
                create_project("unknown", "other", directory=folder)
            with self.assertRaises(ValueError):
                create_project("script", "../outside", directory=folder)


if __name__ == "__main__":
    unittest.main()
