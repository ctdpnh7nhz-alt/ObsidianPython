"""A minimal SQLite JSON document table for small projects."""

import json
import re
import sqlite3


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,62}\Z")


def _table(name):
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
        raise ValueError("table name must contain only letters, digits and underscores")
    return '"' + name + '"'


class Database:
    """Store JSON-compatible records; use sqlite3 directly for relational schemas."""

    def __init__(self, path):
        self._connection = sqlite3.connect(path)

    def create(self, table):
        name = _table(table)
        with self._connection:
            self._connection.execute(f"CREATE TABLE IF NOT EXISTS {name} (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")

    def add(self, table, **values):
        name = _table(table)
        if "id" in values:
            raise ValueError("id is reserved for the database-generated row number")
        data = json.dumps(values, ensure_ascii=False)
        with self._connection:
            cursor = self._connection.execute(f"INSERT INTO {name} (data) VALUES (?)", (data,))
        return cursor.lastrowid

    def all(self, table):
        name = _table(table)
        return [{"id": row_id, **json.loads(data)} for row_id, data in
                self._connection.execute(f"SELECT id, data FROM {name} ORDER BY id")]

    def close(self):
        self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, tb):
        self.close()
