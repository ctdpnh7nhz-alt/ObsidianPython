# ObsidianExplain

Use `obsidian run file.py` or `obsidian explain file.py` to see an error number, file, line, highlighted source and possible fixes. Use `--traceback` before the filename to append the original Python traceback. English is the default; `obsidian explain --language es file.py` selects the complete built-in Spanish catalog. The original Python exception stays visible and source code is never rewritten.

| Code | Exception |
| --- | --- |
| E1001 | SyntaxError |
| E1002 | IndentationError |
| E1003 | NameError |
| E1004 | TypeError |
| E1005 | ValueError |
| E1006 | IndexError |
| E1007 | KeyError |
| E1008 | AttributeError |
| E1009 | ModuleNotFoundError |
| E1010 | ImportError |
| E1011 | ZeroDivisionError |
| E1012 | FileNotFoundError |
| E1013 | PermissionError |
| E1014 | RecursionError |
| E1015 | UnicodeError and subclasses |
| E1016 | MemoryError |
| E1017 | AssertionError |
| E1018 | OverflowError |
| E1101 | ConnectionError |
| E1102 | TimeoutError |
| E1103 | JSONDecodeError |
| E1104 | SQLite errors |
| E1105 | External program failure |
| E1106 | TLS/SSL errors |
| E1107 | TOML configuration errors |
| E1108 | HTTP errors |
| E1109 | DNS resolution errors |
| E1110 | INI configuration errors |
| E1999 | Other exceptions |

The engine uses deterministic rules offline. Extensions can explicitly register an exception class, stable code, message and suggestion with `register_rule`; rules only format exceptions and cannot repair files. It cannot infer your intent or verify that a suggestion will fix the program. Detailed highlights depend on exception position data. Secret redaction is best-effort, so check an error report before sharing it.
