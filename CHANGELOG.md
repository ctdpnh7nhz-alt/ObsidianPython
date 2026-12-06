# Changelog

## 0.2.0 V3 prototype

- Added explicit Easy SDK helpers, SQLite record store and localhost development server.
- Added deterministic `.obs` grammar with generated Python and source maps.
- Added limited offline AST diagnostics and secret redaction heuristics.
- Added isolated pip/venv package commands, dry run and offline wheel install.
- Kept the upstream CPython runtime unmodified; no performance improvement claim.

## 0.1.0 engineering prototype

- Added offline error explanations, CLI, syntax checks, doctor, benchmarks, Linux build and packaging scripts.
- Used official unmodified CPython 3.14.10 source.
- Standard and Lite packaging profiles; verified platform claims remain limited to actual test records.
