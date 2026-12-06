"""Line-oriented grammar with Python expressions, a typed AST and source maps."""

import ast
import io
import keyword
import re
import tokenize
from dataclasses import dataclass, field


_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
_IMPORTS = "from obsidian_sdk.easy import ask, get_json, load, random_numbers, repeat, save, show"


class NaturalSyntaxError(SyntaxError):
    """A syntax error located in an original .obs source file."""


def _error(text, filename, line_number, source):
    raise NaturalSyntaxError(text, (filename, line_number, 1, source))


def _lex(source, filename, line_number):
    """Use CPython's tokenizer for string/number/operator token boundaries."""
    try:
        return [token for token in tokenize.generate_tokens(io.StringIO(source).readline)
                if token.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER)]
    except (tokenize.TokenError, IndentationError) as error:
        _error(str(error), filename, line_number, source)


def _expression(value, filename, line_number, source):
    if not value:
        _error("expected an expression", filename, line_number, source)
    try:
        ast.parse(value, filename, mode="eval")
    except SyntaxError as error:
        _error(error.msg, filename, line_number, source)
    return value


def _identifier(name, filename, line_number, source):
    if not _NAME.fullmatch(name) or keyword.iskeyword(name):
        _error("expected a simple variable name", filename, line_number, source)
    return name


@dataclass
class Statement:
    kind: str
    code: str
    line: int
    children: list = field(default_factory=list)
    otherwise: list = field(default_factory=list)
    else_line: int | None = None


@dataclass
class Translation:
    python: str
    map: dict
    source: str
    filename: str
    tree: list

    def origin(self, generated_line):
        original_line = self.map.get(generated_line)
        lines = self.source.splitlines()
        return original_line, lines[original_line - 1] if original_line and original_line <= len(lines) else ""


def _statement(line, filename, number):
    stripped = line.strip()
    _lex(stripped, filename, number)
    if stripped.startswith("show "):
        expr = _expression(stripped[5:].strip(), filename, number, line)
        return Statement("plain", f"show({expr})", number)
    if stripped.startswith("let "):
        match = re.fullmatch(r"let\s+([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)", stripped)
        if not match:
            _error("use: let name = expression", filename, number, line)
        name = _identifier(match[1], filename, number, line)
        return Statement("plain", f"{name} = {_expression(match[2], filename, number, line)}", number)
    if stripped.startswith("repeat ") and stripped.endswith(":"):
        expr = _expression(stripped[7:-1].strip(), filename, number, line)
        return Statement("repeat", f"for _obs_repeat_{number} in range({expr}):", number)
    if stripped.startswith("if ") and stripped.endswith(":"):
        expr = _expression(stripped[3:-1].strip(), filename, number, line)
        return Statement("if", f"if {expr}:", number)
    if stripped.startswith("function "):
        match = re.fullmatch(r"function\s+([A-Za-z_][A-Za-z_0-9]*)\(([^()]*)\):", stripped)
        if not match:
            _error("use: function name(arg1, arg2):", filename, number, line)
        name = _identifier(match[1], filename, number, line)
        args = [part.strip() for part in match[2].split(",")] if match[2].strip() else []
        for arg in args:
            _identifier(arg, filename, number, line)
        if len(set(args)) != len(args):
            _error("function arguments cannot repeat", filename, number, line)
        return Statement("function", f"def {name}({', '.join(args)}):", number)
    if stripped == "return":
        return Statement("return", "return", number)
    if stripped.startswith("return "):
        return Statement("return", "return " + _expression(stripped[7:].strip(), filename, number, line), number)
    _error("unknown Natural statement; try show, let, if, repeat, function or return", filename, number, line)


def _render(tree, filename, source):
    generated = [_IMPORTS]
    mapping = {}

    def emit(line, origin):
        generated.append(line)
        mapping[len(generated)] = origin

    def body(nodes, depth, parent_line):
        if not nodes:
            emit("    " * depth + "pass", parent_line)
        for node in nodes:
            emit("    " * depth + node.code, node.line)
            if node.kind in ("repeat", "if", "function"):
                body(node.children, depth + 1, node.line)
                if node.kind == "if" and node.else_line is not None:
                    emit("    " * depth + "else:", node.else_line)
                    body(node.otherwise, depth + 1, node.else_line)

    body(tree, 0, 0)
    output = "\n".join(generated) + "\n"
    try:
        compile(output, filename, "exec")
    except SyntaxError as error:
        origin = mapping.get(error.lineno)
        lines = source.splitlines()
        _error(error.msg, filename, origin or 1, lines[(origin or 1) - 1] if lines else "")
    return output, mapping


def translate(source, filename="<memory>"):
    """Parse and compile .obs text without executing it or writing files."""
    tree = []
    # Each entry: (node, current list). Else changes the list for that block.
    stack = []
    for number, line in enumerate(source.splitlines(), start=1):
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        if line != line.lstrip():
            _error("use end to close blocks; do not indent Natural statements", filename, number, line)
        if raw == "end":
            if not stack:
                _error("end has no matching block", filename, number, line)
            stack.pop()
            continue
        if raw == "else:":
            if not stack or stack[-1][0].kind != "if" or stack[-1][1] == "otherwise":
                _error("else needs an if block", filename, number, line)
            stack[-1] = (stack[-1][0], "otherwise")
            stack[-1][0].else_line = number
            continue
        node = _statement(line, filename, number)
        if node.kind == "return" and not any(item[0].kind == "function" for item in stack):
            _error("return needs a function block", filename, number, line)
        if stack:
            parent, branch = stack[-1]
            (parent.otherwise if branch == "otherwise" else parent.children).append(node)
        else:
            tree.append(node)
        if node.kind in ("repeat", "if", "function"):
            stack.append((node, "children"))
    if stack:
        node = stack[-1][0]
        lines = source.splitlines()
        _error("block needs end", filename, node.line, lines[node.line - 1])
    output, mapping = _render(tree, filename, source)
    return Translation(output, mapping, source, filename, tree)
