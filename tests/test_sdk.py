import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from obsidian_sdk import Database, Server, load, random_numbers, repeat, save, show
from obsidian_sdk.easy import get_json


class EasyTests(unittest.TestCase):
    def test_examples_are_real(self):
        stream = io.StringIO()
        repeat(2, show, "hi", file=stream)
        self.assertEqual(stream.getvalue(), "hi\nhi\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "notes.txt")
            save(path, "café")
            self.assertEqual(load(path), "café")
            save(path, "updated")
            self.assertEqual(load(path), "updated")
        self.assertEqual(random_numbers(3, 3, 2), [3, 3])
        with self.assertRaises(ValueError):
            repeat(-1, print, "oops")
        with self.assertRaises(ValueError):
            get_json("http://example.test/data")
        with self.assertRaises(ValueError):
            get_json("https://user:password@example.test/data")

    def test_database_parameterization_and_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "users.db")
            with Database(path) as db:
                db.create("users")
                row = db.add("users", name="A' OR 1=1 --", age=16)
                self.assertEqual(db.all("users"), [{"id": row, "name": "A' OR 1=1 --", "age": 16}])
                with self.assertRaises(ValueError):
                    db.create('users"; DROP TABLE users; --')
                with self.assertRaises(ValueError):
                    db.add("users", id=99)
            with Database(path) as db:
                self.assertEqual(len(db.all("users")), 1)

    def test_local_server(self):
        with Server(port=0) as server:
            server.page("/", "<script>alert(1)</script>")
            server.api("/status", online=True)
            with self.assertRaises(ValueError):
                server.api("/status", online=False)
            host, port = server.start(background=True)
            with urlopen(f"http://{host}:{port}/status", timeout=3) as response:
                self.assertEqual(json.load(response), {"online": True})
            with urlopen(f"http://{host}:{port}/", timeout=3) as response:
                self.assertIn(b"&lt;script&gt;", response.read())
            with self.assertRaises(HTTPError) as error:
                urlopen(f"http://{host}:{port}/missing", timeout=3)
            self.assertEqual(error.exception.code, 404)
            error.exception.close()
        with self.assertRaises(ValueError):
            Server(host="0.0.0.0")


if __name__ == "__main__":
    unittest.main()
