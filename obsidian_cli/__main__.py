"""CLI with lazy error/benchmark imports to keep the happy path cheap."""

import argparse
import os
import sys

from . import VERSION


def run(path, argv, trace, language="en"):
    absolute = os.path.abspath(path)
    if not os.path.isfile(absolute):
        print(f"obsidian: file not found: {path}", file=sys.stderr)
        return 2
    old_argv, old_path = sys.argv, sys.path[:]
    sys.argv = [path, *argv]
    sys.path.insert(0, os.path.dirname(absolute))
    translation = None
    try:
        # compile with the user's filename so errors refer to the real script.
        with open(absolute, "rb") as file:
            source = file.read()
        if absolute.endswith(".obs"):
            import linecache
            from obsidian_natural import translate
            translation = translate(source.decode("utf-8"), absolute)
            generated = translation.python
            linecache.cache[absolute] = (len(generated), None, generated.splitlines(keepends=True), absolute)
            code = compile(generated, absolute, "exec")
        else:
            code = compile(source, absolute, "exec")
        namespace = {"__name__": "__main__", "__file__": absolute,
                     "__package__": None, "__spec__": None, "__cached__": None,
                     "__builtins__": __builtins__}
        exec(code, namespace)  # obsidian: allow A206 - executing the requested compiled program is this command's job
    except SystemExit as error:
        if isinstance(error.code, int):
            return error.code
        if error.code is not None:
            print(error.code, file=sys.stderr)
            return 1
        return 0
    except KeyboardInterrupt:
        print("KeyboardInterrupt", file=sys.stderr)
        return 130
    except Exception as error:
        from obsidian_explain import format_explanation
        print(format_explanation(error, absolute, trace, translation, language), file=sys.stderr)
        return 1
    finally:
        sys.argv, sys.path[:] = old_argv, old_path
    return 0


def check(path):
    import ast
    import warnings
    from obsidian_explain import format_explanation
    absolute = os.path.abspath(path)
    try:
        with open(absolute, "rb") as file:
            source = file.read()
        if absolute.endswith(".obs"):
            from obsidian_natural import translate
            translate(source.decode("utf-8"), absolute)
            print(f"Checked {path}: Natural syntax OK")
            return 0
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            compile(source, absolute, "exec")
            tree = compile(source, absolute, "exec", flags=ast.PyCF_ONLY_AST)
    except (SyntaxError, UnicodeError) as error:
        print(format_explanation(error, absolute), file=sys.stderr)
        return 1
    except OSError as error:
        print(format_explanation(error, absolute), file=sys.stderr)
        return 2
    warnings_found = []
    for warning in caught:
        warnings_found.append((warning.lineno, str(warning.message)))
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            warnings_found.append((node.lineno, "Bare except catches even exit and interrupt; consider except Exception."))
        if isinstance(node, ast.Dict):
            seen = set()
            for key in node.keys:
                if isinstance(key, ast.Constant) and isinstance(key.value, (str, int, float, bytes)):
                    token = (type(key.value), key.value)
                    if token in seen:
                        warnings_found.append((key.lineno, f"Duplicate literal dict key {key.value!r}."))
                    seen.add(token)
    for lineno, message in sorted(warnings_found):
        print(f"{path}:{lineno}: warning: {message}")
    print(f"Checked {path}: syntax OK, {len(warnings_found)} warning(s)")
    return 0


def analyze_file(path):
    from obsidian_intelligence import analyze, analyze_project
    from obsidian_explain import format_explanation
    translation = None
    try:
        if os.path.isdir(path):
            findings = analyze_project(path)
            for finding in findings:
                print(f"{finding.file}:{finding.line}: {finding.certainty} {finding.code}: {finding.message}")
            print(f"Project analysis: {len(findings)} finding(s)")
            return 0
        with open(path, "r", encoding="utf-8") as file:
            source = file.read()
        if path.endswith(".obs"):
            from obsidian_natural import translate
            translation = translate(source, path)
            source = translation.python
        findings = analyze(source, path)
    except (SyntaxError, OSError, UnicodeError) as error:
        print(format_explanation(error, path), file=sys.stderr)
        return 1
    for finding in findings:
        line = translation.origin(finding.line)[0] if translation else finding.line
        display = finding.file or path
        print(f"{display}:{line or finding.line}: {finding.certainty} {finding.code}: {finding.message}")
    print(f"Analysis: {len(findings)} finding(s)")
    return 0


def security_scan(path):
    """Show deterministic security-related findings without running the target."""
    from obsidian_intelligence import analyze, analyze_project
    from obsidian_explain import format_explanation
    security_codes = {"A206", "A207", "A208", "A209"}
    try:
        if os.path.isdir(path):
            findings = analyze_project(path)
        else:
            with open(path, "r", encoding="utf-8") as file:
                findings = analyze(file.read(), path)
    except (SyntaxError, OSError, UnicodeError) as error:
        print(format_explanation(error, path), file=sys.stderr)
        return 2
    findings = [item for item in findings if item.code in security_codes]
    for finding in findings:
        print(f"{finding.file or path}:{finding.line}: {finding.certainty} {finding.code}: {finding.message}")
    print(f"Security scan: {len(findings)} finding(s); static analysis cannot prove a program is secure")
    return 1 if findings else 0


def run_tests(path="."):
    """Run unittest discovery with this interpreter and no shell."""
    import subprocess
    directory = os.path.abspath(path)
    if not os.path.isdir(directory):
        print(f"obsidian: test directory not found: {path}", file=sys.stderr)
        return 2
    start = "tests" if os.path.isdir(os.path.join(directory, "tests")) else "."
    return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", start, "-v"],
                          cwd=directory, check=False).returncode


def translate_file(path, output=None, map_output=None):
    import json
    from pathlib import Path
    from obsidian_natural import translate
    from obsidian_explain import format_explanation
    try:
        source = Path(path).read_text(encoding="utf-8")
        result = translate(source, path)
        if output:
            Path(output).write_text(result.python, encoding="utf-8")
            print(f"Generated {output}")
        else:
            print(result.python, end="")
        if map_output:
            Path(map_output).write_text(json.dumps({"source": str(path), "generated_to_source": result.map}, indent=2) + "\n", encoding="utf-8")
    except (SyntaxError, OSError, UnicodeError) as error:
        print(format_explanation(error, path), file=sys.stderr)
        return 1
    return 0


def doctor(json_output=False):
    import importlib
    import json
    import platform
    import shutil
    diagnostics = {
        "obsidian_version": VERSION,
        "python_version": platform.python_version(),
        "executable": sys.executable,
        "prefix": sys.prefix,
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "cpu_count": os.cpu_count(),
        "virtual_environment": sys.prefix != sys.base_prefix,
        "disk": {},
        "memory_bytes": None,
        "modules": {},
    }
    usage = shutil.disk_usage(os.getcwd())
    diagnostics["disk"] = {"total": usage.total, "free": usage.free}
    try:
        diagnostics["memory_bytes"] = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        pass
    failed = False
    for name in ("ssl", "sqlite3", "asyncio", "venv", "ensurepip", "pip"):
        try:
            importlib.import_module(name)
            available, detail = True, "OK"
        except (ImportError, OSError) as error:
            available, detail = False, f"UNAVAILABLE ({error})"
        diagnostics["modules"][name] = {"available": available, "detail": detail}
        if name in ("ssl", "sqlite3", "asyncio") and not available:
            failed = True
    if json_output:
        print(json.dumps(diagnostics, indent=2))
    else:
        print(f"ObsidianPython tools {VERSION}; interpreter {platform.python_version()}")
        print(f"Executable: {sys.executable}")
        print(f"Prefix: {sys.prefix}")
        print(f"Platform: {diagnostics['platform']} ({diagnostics['architecture']})")
        print(f"CPU threads: {diagnostics['cpu_count'] or 'unknown'}")
        memory = diagnostics["memory_bytes"]
        print(f"Physical RAM: {memory if memory is not None else 'unknown'} bytes")
        print(f"Disk free: {usage.free} bytes")
        for name, result in diagnostics["modules"].items():
            print(f"{name}: {result['detail']}")
        print(f"Virtual environment: {'active' if diagnostics['virtual_environment'] else 'inactive'}")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="obsidian", description="Run and understand ordinary Python scripts")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "explain"):
        sub = commands.add_parser(name, help="Run a Python file with helpful errors")
        sub.add_argument("--traceback", action="store_true", help="Include the original Python traceback")
        sub.add_argument("--language", choices=("en", "es"), default="en", help="Explanation language")
        sub.add_argument("file", help="Python file to run")
        sub.add_argument("args", nargs=argparse.REMAINDER, help="Arguments for the file")
    sub = commands.add_parser("check", help="Check syntax and some mistakes without running the file")
    sub.add_argument("file")
    sub = commands.add_parser("analyze", help="Run offline AST checks without running Python code")
    sub.add_argument("file", help="Python file, Natural file or project directory")
    sub = commands.add_parser("security", help="Scan a Python file or project for selected unsafe patterns")
    sub.add_argument("path", nargs="?", default=".")
    sub = commands.add_parser("test", help="Run unittest discovery for a project")
    sub.add_argument("path", nargs="?", default=".")
    sub = commands.add_parser("new", help="Create a tested starter project")
    sub.add_argument("template", choices=("script", "server", "database"))
    sub.add_argument("name")
    sub.add_argument("--directory", default=".", help="Parent directory for the new project")
    sub = commands.add_parser("translate", help="Inspect generated Python for a .obs file")
    sub.add_argument("file")
    sub.add_argument("--output", help="Write translated Python to this file")
    sub.add_argument("--map", help="Write generated-to-original line map JSON to this file")
    sub = commands.add_parser("environment", help="Show or create a project virtual environment")
    sub.add_argument("--create", action="store_true", help="Create the environment if missing")
    sub = commands.add_parser("install", help="Install packages through pip in a project virtual environment")
    sub.add_argument("--offline", action="store_true", help="Use only wheels from --wheelhouse")
    sub.add_argument("--wheelhouse", help="Directory with locally downloaded wheels")
    sub.add_argument("--dry-run", action="store_true", help="Preview without creating files or downloading")
    sub.add_argument("specs", nargs="+", help="Package names or pinned requirements")
    sub = commands.add_parser("remove", help="Remove packages from the project virtual environment")
    sub.add_argument("--dry-run", action="store_true", help="Preview without changing the environment")
    sub.add_argument("names", nargs="+")
    sub = commands.add_parser("lock", help="Record exact versions from the project environment")
    sub.add_argument("--output", default="obsidian.lock")
    sub = commands.add_parser("restore", help="Install exact versions from an Obsidian lock file")
    sub.add_argument("--file", default="obsidian.lock")
    sub.add_argument("--offline", action="store_true")
    sub.add_argument("--wheelhouse")
    sub.add_argument("--dry-run", action="store_true")
    sub = commands.add_parser("repair", help="Inspect or rebuild a broken project environment")
    sub.add_argument("--apply", action="store_true", help="Preserve the old environment and create a replacement")
    sub = commands.add_parser("sbom", help="Export an offline CycloneDX package inventory")
    sub.add_argument("--output", help="Optional JSON file inside the project")
    commands.add_parser("packages", help="List packages in the project virtual environment")
    sub = commands.add_parser("doctor", help="Inspect this Python installation")
    sub.add_argument("--json", action="store_true", help="Print machine-readable diagnostics")
    sub = commands.add_parser("benchmark", help="Measure this Python against the same-version CPython")
    sub.add_argument("--reference", required=True, help="Path to matching official CPython binary")
    sub.add_argument("--output", help="JSON report path (defaults to stdout)")
    sub.add_argument("--repeats", type=int, default=9)
    commands.add_parser("version", help="Display version")
    args = parser.parse_args(argv)
    if args.command in ("run", "explain"):
        return run(args.file, args.args, args.traceback, args.language)
    if args.command == "check":
        return check(args.file)
    if args.command == "analyze":
        return analyze_file(args.file)
    if args.command == "security":
        return security_scan(args.path)
    if args.command == "test":
        return run_tests(args.path)
    if args.command == "new":
        import json
        from obsidian_templates import create_project
        try:
            result = create_project(args.template, args.name, directory=args.directory)
        except (ValueError, OSError) as error:
            print(f"obsidian: {error}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "translate":
        return translate_file(args.file, args.output, args.map)
    if args.command in ("environment", "install", "remove", "lock", "restore", "repair", "sbom", "packages"):
        import json
        from obsidian_packages import environment, install, lock, packages, remove, repair, restore, sbom
        try:
            if args.command == "environment":
                result = environment(create=args.create)
            elif args.command == "install":
                result = install(args.specs, offline=args.offline, wheelhouse=args.wheelhouse, dry_run=args.dry_run)
            elif args.command == "remove":
                result = remove(args.names, dry_run=args.dry_run)
            elif args.command == "lock":
                result = lock(output=args.output)
            elif args.command == "restore":
                result = restore(args.file, offline=args.offline, wheelhouse=args.wheelhouse,
                                 dry_run=args.dry_run)
            elif args.command == "repair":
                result = repair(apply=args.apply)
            elif args.command == "sbom":
                result = sbom(output=args.output)
            else:
                result = packages()
        except (ValueError, RuntimeError, OSError) as error:
            print(f"obsidian: {error}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "doctor":
        return doctor(args.json)
    if args.command == "benchmark":
        from obsidian_cli.benchmark import benchmark
        try:
            benchmark(args.reference, args.output, args.repeats)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        return 0
    if args.command == "version":
        print(f"ObsidianPython tools {VERSION}; CPython {sys.version.split()[0]}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
