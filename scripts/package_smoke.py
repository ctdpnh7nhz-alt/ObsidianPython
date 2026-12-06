"""Exercise installed package behavior, not merely module imports. Run in an isolated venv."""

import asyncio
import io
import json
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import flask
import numpy
import pandas
import pydantic
import pytest
import requests
from PIL import Image
from fastapi import FastAPI


assert int(numpy.array([1, 2, 3]).sum()) == 6
assert int(pandas.DataFrame({"x": [2, 3]})["x"].sum()) == 5
assert requests.Request("GET", "https://example.test/hello").prepare().url.endswith("/hello")
app = flask.Flask(__name__)
app.add_url_rule("/", "root", lambda: "works")
assert app.test_client().get("/").data == b"works"
api = FastAPI()
api.add_api_route("/", lambda: {"ok": True})


async def check_asgi():
    messages = []
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        messages.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": "GET", "scheme": "http", "path": "/", "raw_path": b"/",
             "query_string": b"", "headers": [], "server": ("test", 80), "client": ("test", 1234)}
    await api(scope, receive, send)
    assert any(m.get("status") == 200 for m in messages)
    assert any(b'"ok":true' in m.get("body", b"") for m in messages)


asyncio.run(check_asgi())


class Person(pydantic.BaseModel):
    name: str
    age: int


assert Person(name="Ana", age="16").age == 16
buffer = io.BytesIO()
Image.new("RGB", (2, 2), "red").save(buffer, format="PNG")
assert Image.open(io.BytesIO(buffer.getvalue())).size == (2, 2)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder, "test_demo.py")
    path.write_text("def test_math(): assert 2 + 2 == 4\n")
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", str(path)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr

names = ["numpy", "pandas", "requests", "Flask", "fastapi", "pytest", "Pillow", "pydantic", "pip"]
print(json.dumps({name: version(name) for name in names}, indent=2))
