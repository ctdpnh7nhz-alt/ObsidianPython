# Offline intelligence rules

`obsidian analyze file.py` parses one file. `obsidian analyze .` recursively parses local Python files, skipping build, distribution, cache and virtual-environment directories. It never imports or executes the target. Natural files can be analyzed after deterministic translation when passed directly.

| Code | Finding | Certainty |
| --- | --- | --- |
| A201 | Statement after return or raise | Confirmed |
| A202 | Duplicate function in one block | Possible |
| A203 | Constant true loop with no visible exit | Possible |
| A204 | Unused import | Possible |
| A205 | Assigned but unused local variable | Possible |
| A206 | `eval` or `exec` use | Possible security risk |
| A207 | Shell invocation or `shell=True` | Possible security risk |
| A208 | File opened outside a context manager | Possible resource leak |
| A209 | Bare `except` | Confirmed pattern |
| A210 | Mutable function default | Possible shared-state bug |
| A211 | Duplicate literal dictionary key | Confirmed |
| A212 | Local import cycle | Confirmed graph cycle |

`obsidian security path` filters A206 through A209. A clean static scan does not prove that code is secure. Dynamic imports, framework behavior, native extensions, data flow and runtime configuration are outside this first analyzer. Findings marked possible need human review and never trigger automatic source changes.

After reviewing an intentional match, suppress only that line with a code and reason: `exec(code)  # obsidian: allow A206 - executes validated generated code`. A suppression on the immediately preceding line also applies. There is no project-wide disable switch.
