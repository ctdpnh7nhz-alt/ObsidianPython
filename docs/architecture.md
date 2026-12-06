# Architecture and research

Selected upstream release: CPython 3.14.10, pinned to commit `b703b2c5e704341d61e367b9b940b77ed11dded0`. The build fetches the source from `https://github.com/python/cpython`. A single configure/build is copied into an official baseline and the two editions, so comparisons have matching build settings. The runtime has no source patches.

| Approach | Benefits | Tradeoffs | Decision |
| --- | --- | --- | --- |
| Customized CPython build | Can tune binaries and bundle selectively | Compiler flags and missing modules can hurt compatibility; each build change needs upstream tests | Use conservative configure flags only |
| CPython distribution with debugging tools | Full Python semantics and C ABI; simpler updates | CLI adds startup and error overhead; Python itself has same memory footprint | **Selected for prototype** |
| Direct CPython runtime edits | Potential for real runtime changes | Long maintenance and security burden, upstream tests needed | Defer until measured evidence supports it |

MicroPython deliberately implements a subset of Python and standard modules, which conflicts with normal desktop package support. PyPy uses a tracing JIT and has different runtime/memory tradeoffs; compatibility with CPython's C API takes work. friendly-traceback demonstrates useful beginner explanations. ObsidianExplain is an original small rule engine with no copied third-party code and no runtime dependency on these projects.

The CLI starts as an ordinary CPython module. Explanations load only after a program error. The source highlight uses Python exception positions when present; when not present it points to the indented source line. Suggestions are intentionally conditional and cannot promise a fix. Normal `python3 script.py` keeps its normal Python traceback.

V3 adds independent, lazily imported modules: `obsidian_sdk` for small explicit APIs; `obsidian_natural` for a deterministic `.obs` grammar and source map; `obsidian_intelligence` for limited AST findings; and `obsidian_packages` for pip inside a project venv. The small localhost server is a development tool. None of these modifies CPython syntax or pollutes normal builtins.

Sources: [CPython releases](https://www.python.org/downloads/source/), [build options](https://docs.python.org/3.14/using/configure.html), [MicroPython](https://github.com/micropython/micropython), [PyPy compatibility](https://pypy.org/compat.html), [friendly-traceback](https://github.com/friendly-traceback/friendly-traceback).
