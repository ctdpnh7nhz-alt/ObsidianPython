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
```

Install from local wheels: `obsidian install --offline --wheelhouse ./wheels numpy==2.5.5`. Packages go into a local `.obsidian-venv`; Lite omits pip and venv. Never install code from a package you don't trust.
