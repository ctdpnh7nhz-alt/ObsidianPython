# ObsidianExplain

Use `obsidian run file.py` or `obsidian explain file.py` to see an error number, file, line, highlighted source and possible fixes. Use `--traceback` before the filename to append the original Python traceback. Error text is included verbatim; source code is never rewritten.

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
| E1999 | Other exceptions |

The engine uses deterministic rules offline. It cannot infer your intent or verify that a suggestion will fix the program. Detailed highlights depend on exception position data. Values and key spellings may be sensitive, so check an error report before sharing it.
