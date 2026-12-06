# Natural Mode grammar (experimental)

Natural Mode accepts `.obs` files with this deterministic, line-based grammar. There is no AI interpretation. Each nonempty statement starts at column one; close each block with `end`. Expressions are ordinary Python expressions parsed by CPython. Translating a file does not run it; `obsidian run file.obs` executes it with normal user permissions.

```text
program   = { statement | comment | blank } ;
statement = "show " expression
          | "let " identifier " = " expression
          | "repeat " expression ":" program "end"
          | "while " expression ":" program "end"
          | "for " identifier " in " expression ":" program "end"
          | "if " expression ":" program [ "else:" program ] "end"
          | "function " identifier "(" [ identifier { "," identifier } ] "):" program "end"
          | "return" [ " " expression ]
          | "stop" | "skip" ;
```

`return` requires a function. `stop` and `skip` mean `break` and `continue` and require a loop. `show` uses the normal Python `show()` helper. The translator emits Python and a generated-to-original line map: `obsidian translate hello.obs --output hello.py --map hello.map.json`. Error summaries point to the original `.obs` line; the optional technical traceback contains the generated Python. Python package imports, more complex code, and large projects can stay as `.py` modules.

Natural Mode performs a conservative undefined-name check inside this closed grammar before generating Python. It does not provide full Python type checking. Natural Mode is experimental and implements only the listed statements. It does not sandbox generated programs. Unknown sentences are errors, never guessed instructions. The core interpreter is unchanged.
