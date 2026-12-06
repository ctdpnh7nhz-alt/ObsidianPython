"""Create a deterministic ZIP of the full project source and pinned CPython archive."""

import hashlib
import sys
import zipfile
from pathlib import Path


root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root.parent / "ObsidianPython-source.zip"
source = root / "runtime" / "cpython-v3.14.10.tar.gz"
expected = "89fe0642e0de6ddb8b51bd9bfd84f38a799609110328e71868629049cf4c85ff"
assert source.is_file(), "Missing pinned upstream CPython source archive"
assert hashlib.sha256(source.read_bytes()).hexdigest() == expected, "CPython archive checksum changed"
ignored = {".git", ".build", "dist", "build", "__pycache__", ".venv", ".obsidian-venv"}
with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in ignored or part.endswith(".egg-info") for part in path.relative_to(root).parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        item = zipfile.ZipInfo(str(Path("ObsidianPython") / path.relative_to(root)),
                               date_time=(2026, 12, 6, 0, 0, 0))
        item.compress_type = zipfile.ZIP_DEFLATED
        item.external_attr = (0o644 << 16)
        with path.open("rb") as file, archive.open(item, "w") as target:
            while chunk := file.read(1024 * 1024):
                target.write(chunk)
print(output)
