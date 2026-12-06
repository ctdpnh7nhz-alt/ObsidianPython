"""A minimal SQLite JSON document table for small projects."""

import json
import re
import sqlite3


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,62}\Z")


def _table(name):
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
        raise ValueError("table name must contain only letters, digits and underscores")
    return '"' + name + '"'


def _row_id(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("row id must be a positive integer")
    return value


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

    def all(self, table, *, limit=10_000):
        name = _table(table)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100_000:
            raise ValueError("limit must be from 1 to 100000")
        return [{"id": row_id, **json.loads(data)} for row_id, data in
                self._connection.execute(f"SELECT id, data FROM {name} ORDER BY id LIMIT ?", (limit,))]

    def get(self, table, row_id):
        name = _table(table)
        row = self._connection.execute(f"SELECT id, data FROM {name} WHERE id = ?",
                                       (_row_id(row_id),)).fetchone()
        return None if row is None else {"id": row[0], **json.loads(row[1])}

    def find(self, table, **matches):
        """Find exact JSON field matches in this small record store."""
        if not matches:
            raise ValueError("find needs at least one field")
        return [row for row in self.all(table)
                if all(row.get(key) == value for key, value in matches.items())]

    def update(self, table, row_id, **values):
        name = _table(table)
        row_id = _row_id(row_id)
        if "id" in values:
            raise ValueError("id cannot be changed")
        current = self.get(table, row_id)
        if current is None:
            return False
        current.pop("id")
        current.update(values)
        data = json.dumps(current, ensure_ascii=False)
        with self._connection:
            self._connection.execute(f"UPDATE {name} SET data = ? WHERE id = ?", (data, row_id))
        return True

    def delete(self, table, row_id):
        name = _table(table)
        with self._connection:
            cursor = self._connection.execute(f"DELETE FROM {name} WHERE id = ?", (_row_id(row_id),))
        return cursor.rowcount == 1

    def close(self):
        self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, tb):
        self.close()
