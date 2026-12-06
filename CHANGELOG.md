# Changelog

## 0.3.0 V3 offline tooling

- Expanded offline analysis from three checks to 12 quality and security rule families, including project import cycles.
- Added `obsidian security` and `obsidian test` commands.
- Added deterministic JSON, SQLite, network, TLS, subprocess and configuration error rules plus an explicit rule extension API.
- Added complete English and Spanish built-in explanation catalogs with explicit CLI selection.
- Added OPM remove, exact-version lock, restore and recovery-first environment repair workflows.
- Added offline CycloneDX 1.5 package inventory export from installed metadata.
- Added regression coverage for package-root scanning and project path containment.
- Added safe ZIP extraction, data helpers, file hashing, secure tokens and scrypt password records to the core SDK.
- Added tested script, localhost server and SQLite project starters plus structured doctor output.
- Added deterministic `for` and `while` loops with `stop` and `skip` to Natural Mode.
- Added conservative undefined-name checks for Natural Mode expressions and scopes.
- Added parameterized SQLite get, find, update and delete operations and stricter local-server privacy headers.
- Kept error rule modules lazy after benchmarks exposed an avoidable startup regression.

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
