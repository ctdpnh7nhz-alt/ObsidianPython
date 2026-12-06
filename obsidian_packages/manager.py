"""OPM first slice: isolated venv, pip, safe argument construction and dry runs."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


_REQUIREMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:\[[A-Za-z0-9_.,-]+\])?(?:(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9_.+*-]+(?:,(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9_.+*-]+)*)?\Z")


def _environment_path(directory):
    return Path(directory).resolve() / ".obsidian-venv"


def _project_file(directory, value):
    root = Path(directory).resolve()
    path = (root / value).resolve() if not Path(value).is_absolute() else Path(value).resolve()
    if path != root and root not in path.parents:
        raise ValueError("file must stay inside the project directory")
    return path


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


def sbom(*, directory=".", output=None):
    """Return a small CycloneDX 1.5 JSON inventory from installed metadata."""
    binary = _python(directory)
    if not binary.is_file():
        raise RuntimeError("no project environment yet; run obsidian environment --create")
    program = (
        "import importlib.metadata as m,json;"
        "print(json.dumps([{'name':d.metadata.get('Name',d.name),'version':d.version,"
        "'license':d.metadata.get('License-Expression') or d.metadata.get('License') or None}"
        " for d in m.distributions()]))"
    )
    result = subprocess.run([str(binary), "-c", program], capture_output=True, text=True, check=True)
    records = json.loads(result.stdout)
    components = []
    for record in sorted(records, key=lambda item: item["name"].lower()):
        normalized = re.sub(r"[-_.]+", "-", record["name"]).lower()
        component = {"type": "library", "name": record["name"], "version": record["version"],
                     "purl": f"pkg:pypi/{quote(normalized)}@{quote(record['version'])}"}
        if record["license"]:
            component["licenses"] = [{"license": {"name": record["license"]}}]
        components.append(component)
    document = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
                "components": components}
    if output:
        destination = _project_file(directory, output)
        destination.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return document


def remove(names, *, directory=".", dry_run=False):
    """Remove named distributions from the project environment."""
    if not names or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) for name in names):
        raise ValueError("remove accepts package names only")
    binary = _python(directory)
    if not binary.is_file():
        raise RuntimeError("no project environment yet; run obsidian environment --create")
    command = [str(binary), "-m", "pip", "uninstall", "-y", *names]
    if dry_run:
        return {"environment": str(binary), "command": command, "executed": False}
    result = subprocess.run(command, check=False)
    if result.returncode:
        raise RuntimeError(f"pip exited with status {result.returncode}; see pip's error above")
    return {"environment": str(binary), "executed": True, "removed": names}


def lock(*, directory=".", output="obsidian.lock"):
    """Write exact installed versions using pip's portable requirement format."""
    binary = _python(directory)
    if not binary.is_file():
        raise RuntimeError("no project environment yet; run obsidian environment --create")
    result = subprocess.run([str(binary), "-m", "pip", "freeze", "--all"],
                            capture_output=True, text=True, check=True)
    destination = _project_file(directory, output)
    destination.write_text(result.stdout, encoding="utf-8")
    return {"file": str(destination), "packages": len([line for line in result.stdout.splitlines() if line])}


def restore(lockfile="obsidian.lock", *, directory=".", offline=False, wheelhouse=None,
            dry_run=False):
    """Install the exact simple requirements recorded by :func:`lock`."""
    path = _project_file(directory, lockfile)
    if not path.is_file():
        raise ValueError(f"lock file not found: {path}")
    specs = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not specs:
        raise ValueError("lock file has no packages")
    return install(specs, directory=directory, offline=offline, wheelhouse=wheelhouse,
                   dry_run=dry_run)


def repair(*, directory=".", apply=False):
    """Inspect an environment, or rebuild it after preserving the old directory."""
    root = _environment_path(directory)
    binary = _python(directory)
    healthy = False
    detail = "environment is missing"
    if binary.is_file():
        probe = subprocess.run([str(binary), "-m", "pip", "--version"],
                               capture_output=True, text=True, check=False)
        healthy = probe.returncode == 0
        detail = "environment and pip are healthy" if healthy else "Python exists but pip is broken"
    if healthy:
        return {"healthy": True, "changed": False, "detail": detail}
    backup = root.with_name(root.name + ".backup")
    counter = 2
    while backup.exists():
        backup = root.with_name(f"{root.name}.backup-{counter}")
        counter += 1
    plan = {"healthy": False, "changed": False, "detail": detail,
            "actions": ([f"move {root} to {backup}"] if root.exists() else []) +
                       [f"create a new environment at {root}"]}
    if not apply:
        return plan
    if root.exists():
        shutil.move(str(root), str(backup))
    try:
        binary = _python(directory, create=True)
    except Exception:
        if root.exists():
            shutil.rmtree(root)
        if backup.exists():
            shutil.move(str(backup), str(root))
        raise
    plan.update(changed=True, python=str(binary), backup=str(backup) if backup.exists() else None)
    return plan
