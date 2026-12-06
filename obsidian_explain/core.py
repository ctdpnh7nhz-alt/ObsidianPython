"""Conservative error explanations. Never evaluates or modifies user code."""

import difflib
import linecache
import os
import re
import traceback


_RULES = {
    SyntaxError: ("E1001", "Python could not read this line as valid code.", "Check punctuation, brackets and quotes near the marker."),
    IndentationError: ("E1002", "The spacing of this line does not fit its block.", "Align it with nearby lines and use consistent spaces."),
    NameError: ("E1003", "This name has not been defined here.", "Check its spelling or define it before using it."),
    TypeError: ("E1004", "An operation received a value of the wrong type.", "Check the types involved and convert values only if that matches your intent."),
    ValueError: ("E1005", "The type is accepted, but this value is not.", "Check the value's allowed range or format."),
    IndexError: ("E1006", "A sequence has no item at that position.", "Check the length before accessing the index."),
    KeyError: ("E1007", "This key is missing from the mapping.", "Check available keys, or use .get() when a missing key is expected."),
    AttributeError: ("E1008", "This object does not have the requested attribute.", "Check the object's type and the attribute spelling."),
    ModuleNotFoundError: ("E1009", "Python could not find this module.", "Check the module name and the packages installed in this interpreter."),
    ImportError: ("E1010", "Python found the module but could not import the requested part.", "Check the imported name and watch for circular imports."),
    ZeroDivisionError: ("E1011", "A calculation tried to divide by zero.", "Check the divisor before dividing."),
    FileNotFoundError: ("E1012", "Python could not find the file or folder.", "Check the path and the current working directory."),
    PermissionError: ("E1013", "The operating system denied access.", "Check file permissions and the chosen path."),
    RecursionError: ("E1014", "A function called itself too many times.", "Check that recursive calls reach a stopping condition."),
    UnicodeError: ("E1015", "Text could not be encoded or decoded with this encoding.", "Check the file's actual encoding and specify it explicitly."),
    MemoryError: ("E1016", "Python could not allocate enough memory.", "Process data in smaller pieces or reduce memory use."),
    AssertionError: ("E1017", "An assertion was false.", "Check the condition and the values it received."),
    OverflowError: ("E1018", "This value is too large for the operation.", "Check the inputs and the supported numeric range."),
}


def redact(text):
    """Hide common secret shapes from displayed diagnostics (best-effort)."""
    text = re.sub(r"-----BEGIN [^-\n]*PRIVATE KEY-----.*?-----END [^-\n]*PRIVATE KEY-----",
                  "<redacted private key>", text, flags=re.DOTALL)
    text = re.sub(r"(?i)(\b(?:password|passphrase|api[_-]?key|access[_-]?token|token|secret|private[_-]?key)\b\s*[:=]\s*)(?:\"[^\"\n]*\"|'[^'\n]*'|[^\s,;]+)",
                  lambda match: match[1] + "<redacted>", text)
    text = re.sub(r"(?i)(authorization\s*:\s*bearer\s+)[^\s]+", r"\1<redacted>", text)
    text = re.sub(r"(https?://)[^/@\s]+:[^/@\s]+@", r"\1<redacted>@", text)
    text = re.sub(r"\bsk-[A-Za-z0-9_-]{12,}\b", "<redacted token>", text)
    return text


def _location(exc, preferred_file=None):
    if isinstance(exc, SyntaxError):
        return (exc.filename or preferred_file or "<unknown>", exc.lineno or 0,
                exc.text or "", exc.offset, getattr(exc, "end_offset", None), None)
    frames = list(traceback.walk_tb(exc.__traceback__)) if exc.__traceback__ else []
    selected = frames[-1] if frames else None
    if preferred_file:
        target = os.path.abspath(preferred_file)
        selected = next(((f, n) for f, n in reversed(frames)
                         if os.path.abspath(f.f_code.co_filename) == target), selected)
    if selected is None:
        return (preferred_file or "<unknown>", 0, "", None, None, None)
    frame, lineno = selected
    filename = frame.f_code.co_filename
    source = linecache.getline(filename, lineno)
    # CPython 3.11+ carries bytecode positions for many failing expressions.
    col = end = None
    try:
        instructions = frame.f_code.co_positions()
        position = next((p for i, p in enumerate(instructions)
                         if i * 2 == frame.f_lasti), None)
        if position and position[0] == lineno:
            col, end = position[2], position[3]
            if col is not None:
                col += 1
            if end is not None:
                end += 1
    except (AttributeError, TypeError, ValueError):
        pass
    return filename, lineno, source, col, end, frame


def explain(exc, preferred_file=None):
    """Return a stable dict containing advice and original exception information."""
    rule = next((value for cls, value in _RULES.items() if isinstance(exc, cls)), None)
    code, message, suggestion = rule or ("E1999", "The program raised an exception.",
                                          "Read the original error below for details.")
    filename, lineno, source, col, end, frame = _location(exc, preferred_file)
    if isinstance(exc, IndentationError):
        code, message, suggestion = _RULES[IndentationError]
    original = f"{type(exc).__name__}: {exc}"
    fixes = [suggestion]
    if isinstance(exc, TypeError):
        match = re.fullmatch(r"unsupported operand type\(s\) for \+: 'int' and 'str'", str(exc))
        if match:
            message = "You tried to add a number to text."
            fixes = ["Convert the text with int(text) if it holds a number.",
                     "Convert the number with str(number) if you want text."]
        elif re.fullmatch(r"unsupported operand type\(s\) for \+: 'str' and 'int'", str(exc)):
            message = "You tried to add text to a number."
            fixes = ["Convert the number with str(number) if you want text.",
                     "Convert the text with int(text) if it holds a number."]
    if isinstance(exc, NameError) and frame is not None:
        name = getattr(exc, "name", None)
        if name:
            names = sorted(set(frame.f_locals) | set(frame.f_globals) | set(frame.f_builtins))
            guesses = difflib.get_close_matches(name, names, n=1, cutoff=0.8)
            if guesses:
                fixes.insert(0, f"Did you mean {guesses[0]!r}?")
    return {"code": code, "file": filename, "line": lineno, "source": source.rstrip("\r\n"),
            "column": col, "end_column": end, "message": message,
            "fixes": fixes, "original": original}


def format_explanation(exc, preferred_file=None, show_traceback=False, source_map=None):
    """Format the explanation; optionally include Python's unmodified traceback."""
    info = explain(exc, preferred_file)
    if source_map is not None:
        original_line, original_source = source_map.origin(info["line"])
        if original_line is not None:
            info.update(line=original_line, source=original_source, column=None, end_column=None)
    lines = [f"OBSIDIAN ERROR {info['code']}", f"File: {info['file']}",
             f"Line: {info['line']}", info["message"]]
    source = info["source"]
    if source:
        lines.append("    " + source)
        col = info["column"]
        if col is not None and 1 <= col <= len(source) + 1:
            end = info["end_column"] or col + 1
            lines.append("    " + " " * (col - 1) + "^" * max(1, min(80, end - col)))
        else:
            lines.append("    " + " " * (len(source) - len(source.lstrip())) + "^")
    lines.extend(["Possible fixes:", *("    " + item for item in info["fixes"]),
                  "Original: " + info["original"]])
    if show_traceback:
        tb = exc.__traceback__
        if preferred_file and tb and not isinstance(exc, SyntaxError):
            target = os.path.abspath(preferred_file)
            for frame, _ in traceback.walk_tb(tb):
                if os.path.abspath(frame.f_code.co_filename) == target:
                    while tb and tb.tb_frame is not frame:
                        tb = tb.tb_next
                    break
        original_trace = (traceback.format_exception_only(type(exc), exc)
                          if isinstance(exc, SyntaxError) else
                          traceback.format_exception(type(exc), exc, tb))
        lines.extend(["", "Standard Python traceback:",
                      "".join(original_trace).rstrip()])
    return redact("\n".join(lines))
