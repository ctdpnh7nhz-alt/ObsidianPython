"""Predictable JSON and CSV helpers built only on the standard library."""

import csv
import json
from pathlib import Path

from .easy import save


def read_json(path, *, max_bytes=20_000_000):
    source = Path(path)
    if source.stat().st_size > max_bytes:
        raise ValueError("JSON file exceeds max_bytes")
    return json.loads(source.read_text(encoding="utf-8"))


def write_json(path, value, *, indent=2):
    text = json.dumps(value, ensure_ascii=False, indent=indent, allow_nan=False) + "\n"
    return save(path, text)


def read_csv(path, *, max_rows=1_000_000):
    """Return CSV rows as dictionaries; large jobs should stream with csv directly."""
    rows = []
    with Path(path).open("r", encoding="utf-8", newline="") as file:
        for number, row in enumerate(csv.DictReader(file), start=1):
            if number > max_rows:
                raise ValueError("CSV exceeds max_rows")
            rows.append(dict(row))
    return rows


def write_csv(path, rows, *, fields=None):
    rows = list(rows)
    if fields is None:
        fields = list(rows[0]) if rows else []
    if not fields:
        raise ValueError("CSV fields cannot be empty")
    destination = Path(path)
    # csv needs newline='', so build in memory and use the atomic text writer.
    import io
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="raise")
    writer.writeheader()
    writer.writerows(rows)
    return save(destination, output.getvalue())
