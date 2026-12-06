# Project starters

The first project generator has three deliberately small templates:

| Command | Result |
| --- | --- |
| `obsidian new script hello` | Terminal greeting with a unit test |
| `obsidian new server local-api` | Localhost page and JSON status route with an HTTP test |
| `obsidian new database records` | SQLite record example using a temporary-database test |

Each project contains `main.py`, `pyproject.toml`, `.gitignore`, a README and tests. Run `obsidian test` inside it. The generator accepts a simple project name and refuses an existing destination, so it never merges into or rewrites an application. These starters use the lightweight core SDK; website, AI, game and production-server templates are not implemented yet.
