# Building and portability

Run `bash scripts/build_linux.sh` from any directory. The script checks the exact commit of the official CPython v3.14.10 source, builds a comparison interpreter, then creates Standard and Lite archives. The official baseline stays in `.build/reference` for benchmarks. Edit neither the upstream source nor the baseline between comparisons. `BUILD_JOBS=2 bash scripts/build_linux.sh` limits memory used by Make.

CPython's [Unix build dependencies](https://devguide.python.org/getting-started/setup-building/) matter. The OpenSSL development headers must be installed before configuring. On hosts missing SQLite, libffi, bzip2 or xz development headers, the script builds those libraries locally from pinned and checksum-checked sources. Build failure is deliberate when SSL, sqlite3, ctypes, bz2, lzma or asyncio do not import. Other optional modules (Tk, readline, curses, dbm and uuid) may be missing if their headers are absent. A missing dependency requires reconfiguring and rebuilding `.build/cpython-build` and `.build/reference`, then deleting `dist/` and rerunning.

The archive uses an ordinary CPython prefix and shell launcher beside its `python3`. The tarball layout should be extracted intact. The binary still depends on compatible host libraries, including libc and libssl. This prototype is not a manylinux or universal static build and is only tested on the build host.

After unpacking, try `bin/obsidian doctor`, `bin/python3 -m venv test-env` (Standard), and the tests. Do not copy just the executable: the standard library, extensions, licenses and scripts are part of the distribution.

Windows x86-64, macOS ARM64 and Linux ARM64 need platform-specific packaging and package tests before support is claimed. The portable-tools workflow checks the Python-level CLI on runners for those architectures but does not build an ObsidianPython runtime there. Linux x86-64 CI builds from the pinned source and uploads trial artifacts. CI does not publish releases.
