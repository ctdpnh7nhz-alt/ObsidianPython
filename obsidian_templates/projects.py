"""Generate conservative starter projects without overwriting user files."""

import re
from pathlib import Path


_COMMON = {
    ".gitignore": "__pycache__/\n*.py[cod]\n.venv/\n.obsidian-venv/\n",
    "pyproject.toml": "[project]\nname = \"{name}\"\nversion = \"0.1.0\"\nrequires-python = \">=3.12\"\n\n[tool.obsidian]\ntemplate = \"{kind}\"\n",
}

_TEMPLATES = {
    "script": {
        "main.py": '''"""Small ObsidianPython script."""\n\nfrom obsidian_sdk import ask, show\n\n\ndef greet(name):\n    return f"Hello, {name}!"\n\n\ndef main():\n    show(greet(ask("Your name? ")))\n\n\nif __name__ == "__main__":\n    main()\n''',
        "tests/test_main.py": '''import unittest\n\nfrom main import greet\n\n\nclass MainTests(unittest.TestCase):\n    def test_greet(self):\n        self.assertEqual(greet("Ana"), "Hello, Ana!")\n\n\nif __name__ == "__main__":\n    unittest.main()\n''',
    },
    "server": {
        "main.py": '''"""Local development server starter."""\n\nfrom obsidian_sdk import Server\n\n\ndef build_server(port=8000):\n    server = Server(port=port)\n    server.page("/", "Hello from ObsidianPython")\n    server.api("/status", online=True)\n    return server\n\n\nif __name__ == "__main__":\n    build_server().start()\n''',
        "tests/test_main.py": '''import json\nimport unittest\nfrom urllib.request import urlopen\n\nfrom main import build_server\n\n\nclass ServerTests(unittest.TestCase):\n    def test_status(self):\n        with build_server(port=0) as server:\n            host, port = server.start(background=True)\n            with urlopen(f"http://{host}:{port}/status", timeout=2) as response:\n                self.assertEqual(json.load(response), {"online": True})\n\n\nif __name__ == "__main__":\n    unittest.main()\n''',
    },
    "database": {
        "main.py": '''"""SQLite record-store starter."""\n\nfrom obsidian_sdk import Database\n\n\ndef add_user(path, name):\n    with Database(path) as database:\n        database.create("users")\n        database.add("users", name=name)\n        return database.all("users")\n\n\nif __name__ == "__main__":\n    print(add_user("users.db", "Alex"))\n''',
        "tests/test_main.py": '''import tempfile\nimport unittest\nfrom pathlib import Path\n\nfrom main import add_user\n\n\nclass DatabaseTests(unittest.TestCase):\n    def test_add_user(self):\n        with tempfile.TemporaryDirectory() as folder:\n            rows = add_user(Path(folder, "users.db"), "Ana")\n        self.assertEqual(rows[0]["name"], "Ana")\n\n\nif __name__ == "__main__":\n    unittest.main()\n''',
    },
}


def template_names():
    return tuple(sorted(_TEMPLATES))


def create_project(kind, name, *, directory="."):
    if kind not in _TEMPLATES:
        raise ValueError(f"unknown template {kind!r}; choose: {', '.join(template_names())}")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}", name):
        raise ValueError("project name must use letters, digits, underscores or hyphens")
    destination = Path(directory).resolve() / name
    if destination.exists():
        raise FileExistsError(f"refusing to overwrite existing path: {destination}")
    files = {path: text.format(name=name.lower().replace("_", "-"), kind=kind)
             for path, text in _COMMON.items()}
    files.update(_TEMPLATES[kind])
    created = []
    try:
        for relative, content in files.items():
            path = destination / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            created.append(str(relative))
        (destination / "README.md").write_text(
            f"# {name}\n\nGenerated from the tested ObsidianPython `{kind}` starter.\n\n"
            "Run `obsidian test` in this folder. Run `obsidian run main.py` to start it.\n",
            encoding="utf-8")
        created.append("README.md")
    except Exception:
        # Only this newly created destination can be removed on a failed generation.
        import shutil
        if destination.exists():
            shutil.rmtree(destination)
        raise
    return {"template": kind, "directory": str(destination), "files": sorted(created)}
