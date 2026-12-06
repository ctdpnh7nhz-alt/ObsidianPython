import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from obsidian_sdk import (Database, Server, extract_zip, file_hash, hash_password, load,
                          random_numbers, read_csv, read_json, repeat, save, secret_token,
                          show, verify_password, write_csv, write_json)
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

    def test_data_and_file_helpers(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / "data.json"
            write_json(data, {"word": "café", "count": 2})
            self.assertEqual(read_json(data), {"word": "café", "count": 2})
            table = root / "table.csv"
            write_csv(table, [{"name": "Ana", "score": 7}])
            self.assertEqual(read_csv(table), [{"name": "Ana", "score": "7"}])
            self.assertEqual(file_hash(data), file_hash(data))
            self.assertEqual(len(file_hash(data)), 64)

    def test_safe_zip_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            good = root / "good.zip"
            with zipfile.ZipFile(good, "w") as archive:
                archive.writestr("inside/note.txt", "safe")
            output = root / "output"
            extract_zip(good, output)
            self.assertEqual((output / "inside/note.txt").read_text(), "safe")
            bad = root / "bad.zip"
            with zipfile.ZipFile(bad, "w") as archive:
                archive.writestr("../outside.txt", "unsafe")
            with self.assertRaises(ValueError):
                extract_zip(bad, root / "bad-output")
            self.assertFalse((root / "outside.txt").exists())
            duplicate = root / "duplicate.zip"
            with zipfile.ZipFile(duplicate, "w") as archive:
                archive.writestr("same.txt", "one")
                archive.writestr("SAME.txt", "two")
            with self.assertRaises(ValueError):
                extract_zip(duplicate, root / "duplicate-output")

    def test_password_hash_and_tokens(self):
        encoded = hash_password("correct horse battery staple")
        self.assertTrue(verify_password("correct horse battery staple", encoded))
        self.assertFalse(verify_password("wrong", encoded))
        self.assertFalse(verify_password("anything", "broken-record"))
        self.assertGreaterEqual(len(secret_token()), 32)
        with self.assertRaises(ValueError):
            get_json("https://user:password@example.test/data")

    def test_database_parameterization_and_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "users.db")
            with Database(path) as db:
                db.create("users")
                row = db.add("users", name="A' OR 1=1 --", age=16)
                self.assertEqual(db.all("users"), [{"id": row, "name": "A' OR 1=1 --", "age": 16}])
                self.assertEqual(db.get("users", row)["age"], 16)
                self.assertEqual(db.find("users", age=16)[0]["id"], row)
                self.assertTrue(db.update("users", row, age=17))
                self.assertEqual(db.get("users", row)["age"], 17)
                self.assertFalse(db.update("users", row + 100, age=18))
                second = db.add("users", name="Temporary")
                self.assertTrue(db.delete("users", second))
                self.assertFalse(db.delete("users", second))
                with self.assertRaises(ValueError):
                    db.create('users"; DROP TABLE users; --')
                with self.assertRaises(ValueError):
                    db.add("users", id=99)
                with self.assertRaises(ValueError):
                    db.get("users", 0)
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
                self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            with urlopen(f"http://{host}:{port}/", timeout=3) as response:
                self.assertIn(b"&lt;script&gt;", response.read())
            with self.assertRaises(HTTPError) as error:
                urlopen(f"http://{host}:{port}/missing", timeout=3)
            self.assertEqual(error.exception.code, 404)
            error.exception.close()
        with self.assertRaises(ValueError):
            Server(host="0.0.0.0")
        with self.assertRaises(TypeError):
            Server(log_requests="yes")


if __name__ == "__main__":
    unittest.main()
