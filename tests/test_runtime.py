"""Run these against the distribution binary as well as a matching baseline."""

import asyncio
import json
import sqlite3
import unittest


class RuntimeSmokeTests(unittest.TestCase):
    def test_language_features(self):
        self.assertEqual([x * x for x in range(5)], [0, 1, 4, 9, 16])
        self.assertEqual("café ☕".encode("utf-8").decode("utf-8"), "café ☕")
        self.assertEqual(json.loads(json.dumps({"a": [1, 2]})), {"a": [1, 2]})

    def test_sqlite_and_asyncio(self):
        connection = sqlite3.connect(":memory:")
        self.assertEqual(connection.execute("select 2 + 3").fetchone()[0], 5)
        self.assertEqual(asyncio.run(asyncio.sleep(0, result=42)), 42)


if __name__ == "__main__":
    unittest.main()
