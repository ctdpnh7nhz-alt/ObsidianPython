"""Conservative offline analysis for Python source and local projects."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Finding:
    code: str
    line: int
    certainty: str
    message: str
    file: str | None = None


class _Scope:
    def __init__(self, kind: str):
        self.kind = kind
        self.loads: set[str] = set()
        self.imports: dict[str, int] = {}
        self.assignments: dict[str, int] = {}


class _Analyzer(ast.NodeVisitor):
    def __init__(self, filename: str):
        self.filename = filename
        self.findings: list[Finding] = []
        self.scopes = [_Scope("module")]
        self.parents: list[ast.AST] = []

    @property
    def scope(self):
        return self.scopes[-1]

    def warn(self, code, node, certainty, message):
        self.findings.append(Finding(code, getattr(node, "lineno", 0), certainty,
                                     message, self.filename))

    def visit(self, node):
        self.parents.append(node)
        try:
            return super().visit(node)
        finally:
            self.parents.pop()

    def finish_scope(self, scope):
        for name, line in scope.imports.items():
            if name not in scope.loads and not name.startswith("_"):
                self.findings.append(Finding("A204", line, "possible",
                                             f"Imported name {name!r} is not used in this scope.", self.filename))
        if scope.kind == "function":
            for name, line in scope.assignments.items():
                if name not in scope.loads and not name.startswith("_") and name not in scope.imports:
                    self.findings.append(Finding("A205", line, "possible",
                                                 f"Local variable {name!r} is assigned but never used.", self.filename))

    def _visit_function(self, node):
        for item in node.decorator_list:
            self.visit(item)
        for item in (*node.args.defaults, *node.args.kw_defaults):
            if item is not None:
                self.visit(item)
                if isinstance(item, (ast.List, ast.Dict, ast.Set)):
                    self.warn("A210", item, "possible",
                              "This mutable default is shared between calls; use None and create it inside the function.")
        scope = _Scope("function")
        self.scopes.append(scope)
        for item in node.body:
            self.visit(item)
        self.finish_scope(scope)
        self.scopes[-2].loads.update(scope.loads - set(scope.assignments))
        self.scopes.pop()

    def visit_FunctionDef(self, node):
        self._visit_function(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        for item in node.decorator_list:
            self.visit(item)
        for item in node.bases:
            self.visit(item)
        for item in node.keywords:
            self.visit(item.value)
        scope = _Scope("class")
        self.scopes.append(scope)
        for item in node.body:
            self.visit(item)
        self.finish_scope(scope)
        self.scopes[-2].loads.update(scope.loads - set(scope.assignments))
        self.scopes.pop()

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.scope.loads.add(node.id)
        elif isinstance(node.ctx, (ast.Store, ast.Del)):
            self.scope.assignments.setdefault(node.id, node.lineno)

    def visit_Assign(self, node):
        if (any(isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets)
                and isinstance(node.value, (ast.List, ast.Tuple))):
            self.scope.loads.update(item.value for item in node.value.elts
                                    if isinstance(item, ast.Constant) and isinstance(item.value, str))
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname or alias.name.split(".", 1)[0]
            self.scope.imports.setdefault(name, node.lineno)
            self.scope.assignments.setdefault(name, node.lineno)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == "*":
                continue
            name = alias.asname or alias.name
            self.scope.imports.setdefault(name, node.lineno)
            self.scope.assignments.setdefault(name, node.lineno)

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.warn("A209", node, "confirmed",
                      "Bare except also catches program exit and keyboard interrupt; catch Exception or a specific error.")
        self.generic_visit(node)

    def visit_Dict(self, node):
        seen = set()
        for key in node.keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, (str, int, float, bytes)):
                token = (type(key.value), key.value)
                if token in seen:
                    self.warn("A211", key, "confirmed", f"Duplicate literal dictionary key {key.value!r}.")
                seen.add(token)
        self.generic_visit(node)

    def visit_Call(self, node):
        name = _call_name(node.func)
        if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
            self.warn("A206", node, "possible",
                      f"{name.split('.')[-1]} executes dynamic code; never pass untrusted input to it.")
        if name in {"os.system", "os.popen"}:
            self.warn("A207", node, "possible",
                      f"{name} invokes a shell; prefer subprocess with an argument list and no shell.")
        if name.startswith("subprocess.") and any(
                item.arg == "shell" and isinstance(item.value, ast.Constant) and item.value.value is True
                for item in node.keywords):
            self.warn("A207", node, "possible",
                      "shell=True can allow command injection; use an argument list when possible.")
        if name == "open" and not self._inside_with_item(node):
            self.warn("A208", node, "possible",
                      "This opened file may leak if an error occurs; use with open(...) when practical.")
        self.generic_visit(node)

    def _inside_with_item(self, node):
        for parent in reversed(self.parents[:-1]):
            if isinstance(parent, (ast.With, ast.AsyncWith)):
                return any(item.context_expr is node for item in parent.items)
            if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                break
        return False


def _call_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _call_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""


def _control_flow_findings(tree, filename):
    findings = []

    def scan_block(statements):
        definitions = set()
        unreachable = False
        for node in statements:
            if unreachable:
                findings.append(Finding("A201", node.lineno, "confirmed",
                                        "This statement is unreachable after a return or raise.", filename))
                unreachable = False
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name in definitions:
                    findings.append(Finding("A202", node.lineno, "possible",
                                            f"Function {node.name!r} is defined twice in this block.", filename))
                definitions.add(node.name)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                scan_block(node.body)
            elif isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With,
                                   ast.AsyncWith, ast.Try, ast.TryStar)):
                scan_block(node.body)
                scan_block(getattr(node, "orelse", ()))
                for handler in getattr(node, "handlers", ()):
                    scan_block(handler.body)
                scan_block(getattr(node, "finalbody", ()))
            if isinstance(node, (ast.Return, ast.Raise)):
                unreachable = True

    scan_block(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            if not any(isinstance(child, (ast.Break, ast.Return, ast.Raise, ast.Yield, ast.Await))
                       for child in ast.walk(node)):
                findings.append(Finding("A203", node.lineno, "possible",
                                        "This while True loop has no visible exit; check how it stops.", filename))
    return findings


def analyze(source, filename="<memory>"):
    """Return sorted diagnostics without executing or importing the program."""
    tree = ast.parse(source, filename=filename)
    visitor = _Analyzer(filename)
    visitor.visit(tree)
    visitor.finish_scope(visitor.scopes[0])
    findings = _control_flow_findings(tree, filename) + visitor.findings
    lines = source.splitlines()

    def suppressed(item):
        candidates = lines[max(0, item.line - 2):item.line]
        for line in candidates:
            match = re.search(r"#\s*obsidian:\s*allow\s+((?:A[0-9]{3})(?:\s*,\s*A[0-9]{3})*)\b", line)
            if match and item.code in {code.strip() for code in match.group(1).split(",")}:
                return True
        return False

    findings = [item for item in findings if not suppressed(item)]
    unique = {(item.file, item.line, item.code, item.message): item for item in findings}
    return sorted(unique.values(), key=lambda item: (item.file or "", item.line, item.code))


_SKIP_PARTS = {".git", ".build", ".venv", ".obsidian-venv", "build", "dist", "__pycache__"}


def analyze_project(directory):
    """Analyze local Python files and report direct local import cycles."""
    root = Path(directory).resolve()
    files = sorted(path for path in root.rglob("*.py")
                   if not any(part in _SKIP_PARTS for part in path.relative_to(root).parts))
    modules = {}
    findings = []
    trees = {}
    for path in files:
        relative = path.relative_to(root)
        parts = list(relative.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        module = ".".join(parts)
        if module:
            modules[module] = path
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        if module:
            trees[module] = (path, tree)
        findings.extend(analyze(source, str(path)))

    graph = {name: set() for name in modules}
    import_lines = {}
    for module, (_, tree) in trees.items():
        package = module.split(".")[:-1]
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                remove = max(0, node.level - 1)
                base_parts = package[:len(package) - remove] if remove else package
                base = ".".join([*base_parts, *(node.module or "").split(".")]).strip(".")
                targets = [base, *(f"{base}.{alias.name}".strip(".") for alias in node.names)]
            for target in targets:
                local = next((name for name in modules if target == name or target.startswith(name + ".")), None)
                if local and local != module:
                    graph[module].add(local)
                    import_lines[(module, local)] = node.lineno

    reported = set()

    def walk(node, path):
        if node in path:
            cycle = path[path.index(node):] + [node]
            key = tuple(sorted(set(cycle)))
            if key not in reported:
                reported.add(key)
                source, target = cycle[-2], cycle[-1]
                findings.append(Finding("A212", import_lines.get((source, target), 1), "confirmed",
                                        "Local import cycle: " + " -> ".join(cycle), str(modules[source])))
            return
        for target in graph.get(node, ()):
            walk(target, [*path, node])

    for module in graph:
        walk(module, [])
    return sorted(findings, key=lambda item: (item.file or "", item.line, item.code))
