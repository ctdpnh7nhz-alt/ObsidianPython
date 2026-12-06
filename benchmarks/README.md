# Benchmarks

`obsidian benchmark --reference .build/reference/bin/python3 --output benchmarks/results-local.json --repeats 9` compares matching patch versions with alternating processes. The JSON file holds all raw timings, medians, CPU info and limitations.

Measures warm process startup, peak RSS, idle RSS, numeric loop, file work, JSON, imports, and error reporting overhead. Installation size is counted in bytes excluding symlink targets. Controlled cold startup is **unmeasured** because the prototype cannot safely flush the host filesystem cache; the first process run is a warmup. Memory measurements come from Linux `wait4` and `/proc`.

## Measured on this Linux x86-64 host

AMD EPYC 9V74, CPython 3.14.10, ObsidianPython tools 0.3.0, nine alternating runs per case. Values are medians, rounded. Full raw readings and full hardware/method fields: [Standard JSON](results-local.json), [Lite JSON](results-lite-local.json).

| Case | Official baseline | Standard | Official baseline (Lite run) | Lite |
| --- | ---: | ---: | ---: | ---: |
| Warm startup, ms | 12.43 | 12.13 | 11.83 | 11.61 |
| Idle RSS, KiB | 9,156 | 8,972 | 9,204 | 8,916 |
| Peak startup RSS, KiB | 18,152 | 18,152 | 18,156 | 18,156 |
| Numeric workload, ms | 24.30 | 24.31 | 23.78 | 23.97 |
| File workload, ms | 29.00 | 29.75 | 28.38 | 29.34 |
| JSON workload, ms | 23.09 | 23.23 | 22.82 | 22.52 |
| Module imports, ms | 68.96 | 71.07 | 68.11 | 68.40 |
| Failing script + error output, ms | 42.82 | 54.21 | 37.28 | 53.69 |
| Installed bytes | 245,931,026 | 246,378,636 | 245,931,026 | 27,191,203 |

These are local observations, not portable speed claims. The baseline and Standard are copies of one build; their small timing differences are measurement noise or environment effects. Lite takes about **89% less installed space** than the baseline here because it removes development files and strips debug symbols. The 20% idle memory and 15% startup speed targets were **not demonstrated**; error reporting added about 11 ms on Standard and 16 ms on Lite to this small failing program. Controlled cold startup was **not measured**.
