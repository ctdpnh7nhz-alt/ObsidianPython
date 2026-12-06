# Five-minute guide

## Easy Python

Save `hello.py`:

```python
from obsidian_sdk import show, ask, repeat, save

name = ask("Your name? ")
show("Hello", name)
repeat(2, show, "You can do this")
save("notes.txt", "My first program")
```

Run `obsidian run hello.py`. The helpers are imported explicitly. Plain Python still works normally.

## A tiny database

```python
from obsidian_sdk import Database, show

with Database("users.db") as db:
    db.create("users")
    db.add("users", name="Alex")
    show(db.all("users"))
```

This example stores JSON records in SQLite. For relational data, use Python's full `sqlite3` library.

## Natural Mode

Save `hello.obs`:

```text
let name = "world"
repeat 2:
show "Hello, " + name
end
```

`obsidian translate hello.obs` shows the generated Python. `obsidian run hello.obs` runs it. `obsidian check hello.obs` parses it without running it. The words `if`, `else:`, `function name(args):`, `return`, and `end` are supported. See [the full grammar](natural.md).

## A local development server

```python
from obsidian_sdk import Server

server = Server(port=8000)
server.page("/", "Hello")
server.api("/status", online=True)
server.start()
```

Open `http://127.0.0.1:8000/status`. This server is for local learning, with fixed GET routes; use an established framework and server for production.

## Packages, offline included

Standard has pip and venv. From a project folder:

```sh
obsidian install --dry-run numpy
obsidian install numpy
obsidian packages
obsidian lock
obsidian sbom --output sbom.json
obsidian remove --dry-run numpy
```

Install from local wheels: `obsidian install --offline --wheelhouse ./wheels numpy==2.5.5`. `obsidian restore --offline --wheelhouse ./wheels` restores the simple exact-version `obsidian.lock`. `obsidian sbom` prints an offline CycloneDX 1.5 inventory from installed package metadata. `obsidian repair` only previews recovery; `obsidian repair --apply` moves a broken environment to a backup before rebuilding it. Packages go into a local `.obsidian-venv`; Lite omits pip and venv. Never install code from a package you don't trust.

## Analyze without running

`obsidian analyze .` scans local Python files for quality and safety patterns, including circular imports. `obsidian security .` shows the security-related subset and exits with status 1 when it finds something. These checks do not execute the project and they can still miss real problems or report harmless code. `obsidian test` runs standard `unittest` discovery.

## Start a project

Run `obsidian new script hello`, `obsidian new server local-api` or `obsidian new database records`. The generator creates a small project and tests, then refuses to touch that destination again if it already exists. Enter the generated folder and run `obsidian test`.
