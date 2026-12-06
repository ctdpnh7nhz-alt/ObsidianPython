# Benchmarks

`obsidian benchmark --reference .build/reference/bin/python3 --output benchmarks/results-local.json --repeats 9` compares matching patch versions with alternating processes. The JSON file holds all raw timings, medians, CPU info and limitations.

Measures warm process startup, peak RSS, idle RSS, numeric loop, file work, JSON, imports, and error reporting overhead. Installation size is counted in bytes excluding symlink targets. Controlled cold startup is **unmeasured** because the prototype cannot safely flush the host filesystem cache; the first process run is a warmup. Memory measurements come from Linux `wait4` and `/proc`.

## Measured on this Linux x86-64 host

AMD EPYC 9V74, CPython 3.14.10, ObsidianPython tools 0.2.0, nine alternating runs per case. Values are medians, rounded. Full raw readings and full hardware/method fields: [Standard JSON](results-local.json), [Lite JSON](results-lite-local.json).

| Case | Official baseline | Standard | Official baseline (Lite run) | Lite |
| --- | ---: | ---: | ---: | ---: |
| Warm startup, ms | 10.33 | 9.89 | 12.44 | 10.95 |
| Idle RSS, KiB | 9,212 | 9,008 | 9,228 | 8,916 |
| Peak startup RSS, KiB | 17,864 | 17,864 | 17,832 | 17,832 |
| Numeric workload, ms | 23.91 | 23.84 | 23.01 | 22.40 |
| File workload, ms | 26.09 | 26.50 | 26.20 | 26.40 |
| JSON workload, ms | 23.78 | 22.05 | 21.99 | 21.45 |
| Module imports, ms | 61.80 | 63.20 | 61.14 | 64.07 |
| Failing script + error output, ms | 33.81 | 44.58 | 33.82 | 46.24 |
| Installed bytes | 245,931,026 | 246,328,610 | 245,931,026 | 27,141,177 |

These are local observations, not portable speed claims. The baseline and Standard are copies of one build; their small timing differences are measurement noise or environment effects. Lite takes about **89% less installed space** than the baseline here because it removes development files and strips debug symbols. The 20% idle memory and 15% startup speed targets were **not demonstrated**; error reporting added roughly 11–12 ms to this small failing program. Controlled cold startup was **not measured**.
