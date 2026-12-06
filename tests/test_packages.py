import json
import importlib.util
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from obsidian_packages import environment, install, lock, packages, remove, repair, restore, sbom


class PackageTests(unittest.TestCase):
    def test_preview_and_rejection_without_side_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            wheelhouse = Path(folder, "wheels")
            wheelhouse.mkdir()
            plan = install(["tiny_demo==0.1"], directory=folder, offline=True,
                           wheelhouse=wheelhouse, dry_run=True)
            self.assertFalse(plan["executed"])
            self.assertFalse(environment(folder)["exists"])
            self.assertIn("--no-index", plan["command"])
            for value in ("--index-url", "git+https://example.test/evil", "../../evil"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    install([value], directory=folder)

    @unittest.skipUnless(importlib.util.find_spec("venv") and importlib.util.find_spec("ensurepip"),
                         "Lite omits venv and ensurepip")
    def test_offline_wheel_install(self):
        with tempfile.TemporaryDirectory() as folder:
            wheelhouse = Path(folder, "wheels")
            wheelhouse.mkdir()
            wheel = wheelhouse / "tiny_demo-0.1-py3-none-any.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("tiny_demo.py", "VALUE = 42\n")
                archive.writestr("tiny_demo-0.1.dist-info/METADATA", "Metadata-Version: 2.1\nName: tiny-demo\nVersion: 0.1\n")
                archive.writestr("tiny_demo-0.1.dist-info/WHEEL", "Wheel-Version: 1.0\nGenerator: tests\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
                archive.writestr("tiny_demo-0.1.dist-info/RECORD", "")
            result = install(["tiny_demo==0.1"], directory=folder, offline=True, wheelhouse=wheelhouse)
            self.assertTrue(result["executed"])
            binary = environment(folder)["python"]
            self.assertEqual(subprocess.check_output([binary, "-c", "import tiny_demo;print(tiny_demo.VALUE)"], text=True).strip(), "42")
            self.assertIn("tiny-demo", [item["name"].lower() for item in packages(folder)])
            locked = lock(directory=folder)
            self.assertGreaterEqual(locked["packages"], 1)
            lock_text = Path(locked["file"]).read_text(encoding="utf-8").lower()
            self.assertIn("tiny-demo==0.1", lock_text)
            self.assertFalse(restore(directory=folder, dry_run=True)["executed"])
            self.assertFalse(remove(["tiny-demo"], directory=folder, dry_run=True)["executed"])
            inventory = sbom(directory=folder, output="sbom.json")
            self.assertEqual(inventory["bomFormat"], "CycloneDX")
            self.assertIn("tiny-demo", [item["name"].lower() for item in inventory["components"]])
            self.assertTrue(Path(folder, "sbom.json").is_file())
            with self.assertRaises(ValueError):
                lock(directory=folder, output="../outside.lock")

    def test_repair_preview_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            broken = Path(folder, ".obsidian-venv")
            broken.mkdir()
            plan = repair(directory=folder)
            self.assertFalse(plan["healthy"])
            self.assertFalse(plan["changed"])
            self.assertTrue(broken.is_dir())
            self.assertFalse(Path(folder, ".obsidian-venv.backup").exists())


if __name__ == "__main__":
    unittest.main()
