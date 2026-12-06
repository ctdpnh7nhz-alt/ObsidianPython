"""OPM first slice: isolated venv, pip, safe argument construction and dry runs."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path


_REQUIREMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:\[[A-Za-z0-9_.,-]+\])?(?:(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9_.+*-]+(?:,(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9_.+*-]+)*)?\Z")


def _environment_path(directory):
    return Path(directory).resolve() / ".obsidian-venv"


def _python(directory, *, create=False):
    if sys.prefix != sys.base_prefix:
        return Path(sys.executable)
    path = _environment_path(directory)
    binary = path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not binary.is_file() and create:
        try:
            subprocess.run([sys.executable, "-m", "venv", str(path)], check=True)
        except subprocess.CalledProcessError as error:
            raise RuntimeError("could not create a virtual environment; use Standard with venv and ensurepip") from error
    return binary


def environment(directory=".", *, create=False):
    binary = _python(directory, create=create)
    return {"python": str(binary), "exists": binary.is_file(),
            "active": sys.prefix != sys.base_prefix}


def install(specs, *, directory=".", offline=False, wheelhouse=None, dry_run=False):
    """Install named requirements in an isolated venv; do not accept pip flags as specs."""
    if not specs or any(not _REQUIREMENT.fullmatch(spec) for spec in specs):
        raise ValueError("use package names such as numpy or numpy==2.5.5; flags and URLs need a separate explicit workflow")
    if offline:
        if wheelhouse is None or not Path(wheelhouse).is_dir():
            raise ValueError("offline installs need an existing --wheelhouse directory")
    elif wheelhouse is not None:
        raise ValueError("--wheelhouse requires --offline")
    binary = _python(directory, create=not dry_run)
    command = [str(binary), "-m", "pip", "install", "--disable-pip-version-check"]
    if offline:
        command.extend(["--no-index", "--find-links", str(Path(wheelhouse).resolve())])
    command.extend(specs)
    if dry_run:
        return {"environment": str(binary), "command": command, "executed": False}
    result = subprocess.run(command, check=False)
    if result.returncode:
        raise RuntimeError(f"pip exited with status {result.returncode}; see pip's error above")
    return {"environment": str(binary), "executed": True, "packages": specs}


def packages(directory="."):
    binary = _python(directory)
    if not binary.is_file():
        raise RuntimeError("no project environment yet; run obsidian environment --create")
    result = subprocess.run([str(binary), "-m", "pip", "list", "--format=json"],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)
