# Compatibility tracking

The distribution uses CPython without interpreter patches, so normal language syntax, module imports and `.py` files are expected to behave as upstream. That design choice is not a substitute for actually testing packages.

| Check | Status |
| --- | --- |
| Python language, file paths, Unicode, exceptions | V3 expanded to 22 tests on Standard; one package installer test is skipped on Lite by design |
| asyncio, sqlite3, ssl, ctypes, bz2, lzma | Imported on both editions; asyncio and SQLite have functional tests |
| pip 26.2.2 and venv | Standard only; pip version check, venv creation and basic pip installation passed |
| NumPy 2.5.5, pandas 3.1.2, requests 2.34.2, Flask 3.1.3 | Installed in a Standard venv, functional smoke tests passed |
| FastAPI 0.165.2, pytest 9.2.0, Pillow 13.0.0, Pydantic 2.14.4 | Installed in the same venv, functional smoke tests passed |

Test evidence: `scripts/package_smoke.py`, isolated environment recorded in `.build/package-smoke.json` on the test host. This is a narrow smoke test, not a promise that every API of these packages works. Other versions and platforms have not been tested.

Never install untrusted code merely to fill a check box. Third-party versions need their own test records and a normal package index or wheelhouse. Lite intentionally excludes pip and venv; do not claim the same package workflow for Lite.
