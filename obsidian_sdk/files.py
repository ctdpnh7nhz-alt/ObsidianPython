"""Small file helpers with explicit limits and safe defaults."""

import hashlib
import os
import shutil
import stat
import zipfile
from pathlib import Path


def file_hash(path, *, algorithm="sha256", chunk_size=1024 * 1024):
    """Return a streaming file digest using an available hashlib algorithm."""
    if algorithm not in hashlib.algorithms_available or algorithm.lower() in {"md5", "sha1"}:
        raise ValueError("choose an available modern hash such as sha256 or sha512")
    if not isinstance(chunk_size, int) or not 4096 <= chunk_size <= 16 * 1024 * 1024:
        raise ValueError("chunk_size must be from 4096 to 16777216")
    digest = hashlib.new(algorithm)
    with Path(path).open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def extract_zip(archive, destination, *, max_files=10_000, max_bytes=1_000_000_000):
    """Extract a ZIP after rejecting traversal, links and oversized contents."""
    if not isinstance(max_files, int) or not 1 <= max_files <= 100_000:
        raise ValueError("max_files must be from 1 to 100000")
    if not isinstance(max_bytes, int) or not 1 <= max_bytes <= 10_000_000_000:
        raise ValueError("max_bytes must be from 1 to 10000000000")
    root = Path(destination).resolve()
    with zipfile.ZipFile(archive) as source:
        members = source.infolist()
        if len(members) > max_files:
            raise ValueError("archive contains too many entries")
        if sum(item.file_size for item in members) > max_bytes:
            raise ValueError("archive expands beyond max_bytes")
        checked = []
        targets = set()
        for item in members:
            name = item.filename.replace("\\", "/")
            target = (root / name).resolve()
            mode = item.external_attr >> 16
            if name.startswith("/") or target != root and root not in target.parents:
                raise ValueError(f"unsafe archive path: {item.filename!r}")
            if stat.S_ISLNK(mode):
                raise ValueError(f"archive links are not allowed: {item.filename!r}")
            key = os.path.normcase(str(target)).casefold()
            if key in targets:
                raise ValueError(f"duplicate archive destination: {item.filename!r}")
            if item.flag_bits & 0x1:
                raise ValueError(f"encrypted archive entries are not supported: {item.filename!r}")
            targets.add(key)
            checked.append((item, target))
        root.mkdir(parents=True, exist_ok=True)
        for item, target in checked:
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(item) as incoming, target.open("wb") as outgoing:
                shutil.copyfileobj(incoming, outgoing, length=1024 * 1024)
            permissions = (item.external_attr >> 16) & 0o777
            if permissions:
                os.chmod(target, permissions & 0o755)
    return root
