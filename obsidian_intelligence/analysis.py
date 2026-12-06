"""Conservative AST checks suitable for a first offline analyzer."""

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    code: str
    line: int
    certainty: str
    message: str


def analyze(source, filename="<memory>"):
    """Return sorted diagnostics without executing or importing the project."""
    tree = ast.parse(source, filename=filename)
    findings = []

    def scan_block(statements):
        definitions = set()
        unreachable = False
        for node in statements:
            if unreachable:
                findings.append(Finding("A201", node.lineno, "confirmed", "This statement is unreachable after a return or raise."))
                unreachable = False  # One warning per unreachable region.
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name in definitions:
                    findings.append(Finding("A202", node.lineno, "possible", f"Function {node.name!r} is defined twice in this block."))
                definitions.add(node.name)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                scan_block(node.body)
            elif isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)):
                scan_block(node.body)
                if hasattr(node, "orelse"):
                    scan_block(node.orelse)
                for handler in getattr(node, "handlers", ()):
                    scan_block(handler.body)
                if hasattr(node, "finalbody"):
                    scan_block(node.finalbody)
            if isinstance(node, (ast.Return, ast.Raise)):
                unreachable = True

    scan_block(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            if not any(isinstance(child, (ast.Break, ast.Return, ast.Raise, ast.Yield, ast.Await))
                       for child in ast.walk(node)):
                findings.append(Finding("A203", node.lineno, "possible", "This while True loop has no visible exit; check how it stops."))
    return sorted(findings, key=lambda item: (item.line, item.code))
