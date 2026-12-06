# Release readiness

Status: Linux x86-64 engineering prototype built and tested on one host. V3 adds experimental modules to the same unmodified CPython runtime. Do not label it a production or multi-platform release.

## Gates

- Official CPython 3.14.10 source and pinned commit: verified at checkout and archived with SHA-256.
- Interpreter compiled: both Standard and Lite archives built on Linux x86-64, CPython 3.14.10.
- Core SSL, SQLite, asyncio, ctypes, bz2 and lzma: imports succeeded on both editions.
- CLI and 28 built-in error classes: 43 automated tests passed on the build host and Standard; Lite passed the same suite with one package test skipped because pip and venv are intentionally absent.
- V3 SDK, `.obs` translation, offline analyzer, templates and OPM: automated behavior tests cover data/file security helpers, SQLite CRUD, loopback HTTP, Spanish explanations, source mapping, Natural semantics, non-executing project scans, local import cycles, security rules, generated projects, isolated wheel installation, SBOM export, locks and repair previews.
- pip 26.2.2 and venv: Standard environment creation and package installation succeeded.
- Third-party smoke tests: NumPy 2.5.5, pandas 3.1.2, requests 2.34.2, Flask 3.1.3, FastAPI 0.165.2, pytest 9.2.0, Pillow 13.0.0, Pydantic 2.14.4 passed in one Standard venv.
- Benchmarks: nine measured repetitions per workload and edition. [Raw Standard](../benchmarks/results-local.json) and [raw Lite](../benchmarks/results-lite-local.json). Results should be remeasured after each code/package change.
- Cold startup and cross-platform runtime builds: pending. Portable CLI tests passed in CI on Windows x86-64, macOS ARM64 and Linux ARM64 using host CPython; these do not verify distribution archives on those platforms.
- No telemetry or paid APIs: implementation has none.
- [Public GitHub source repository](https://github.com/ctdpnh7nhz-alt/ObsidianPython): published with source, tutorials and CI. The Linux workflow builds and uploads trial artifacts; no production release has been published.

Optional CPython extensions unavailable on this build host: `readline`, `_curses`, native `_dbm`/`_gdbm`, `_tkinter` and `_uuid`. Those need matching development headers, followed by a rebuild. The Linux tarballs depend on compatible glibc and OpenSSL; portability outside this host remains unverified. A full upstream CPython test suite and cross-platform distribution builds have **not** been run. Controlled cold startup was not measured. Lite is 27,191,203 bytes installed versus 246,378,636 bytes Standard in the clean benchmark runs; idle memory and warm startup targets were not demonstrated, and enhanced error output adds measured overhead on a failing script.

The JSON benchmark report and local tests are evidence for this host alone. Rebuild and retest after changes to compiler, dependencies, architecture or CPython version.
