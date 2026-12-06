# ObsidianPython

![Python 3.14](https://img.shields.io/badge/CPython-3.14.10-3776AB)
![Linux prototype](https://img.shields.io/badge/runtime-Linux%20x86--64%20prototype-555555)
![MIT and PSF](https://img.shields.io/badge/licenses-MIT%20%2B%20PSF-2B7A58)
[![Linux build](https://github.com/ctdpnh7nhz-alt/ObsidianPython/actions/workflows/linux.yml/badge.svg)](https://github.com/ctdpnh7nhz-alt/ObsidianPython/actions/workflows/linux.yml)
[![Portable CLI](https://github.com/ctdpnh7nhz-alt/ObsidianPython/actions/workflows/portable-tools.yml/badge.svg)](https://github.com/ctdpnh7nhz-alt/ObsidianPython/actions/workflows/portable-tools.yml)

**Ordinary CPython with simpler tools for learning and building.** ObsidianPython is an independent project, not an official Python Software Foundation product. The core interpreter is unmodified CPython 3.14.10. This is an engineering prototype, not a production release.

## Try it

```python
from obsidian_sdk import show, ask, repeat

name = ask("Your name? ")
show("Hello", name)
repeat(2, show, "You can do this")
```

```sh
obsidian run hello.py
obsidian check hello.py
obsidian analyze hello.py
obsidian security .
obsidian test
obsidian new server my-api
obsidian install --dry-run numpy
```

The SDK uses explicit imports; regular `.py` scripts run as normal. A small optional `.obs` grammar translates to inspectable Python: `obsidian translate examples/hello.obs`.

## Install or build

Linux x86-64 source build: `bash scripts/build_linux.sh`. You need GCC, Make, Git, curl and OpenSSL development headers. Missing SQLite, libffi, bzip2 and xz headers are fetched from pinned upstream sources. The official CPython archive is included in the downloadable source ZIP; the public Git repository downloads pinned CPython when building. See [building](docs/building.md) for details.

- **Standard**: pip, venv, core SDK, CLI and CPython development files.
- **Lite**: small runtime, CLI and core helpers; no pip, venv, Tk or development headers.

Run `dist/ObsidianPython-Standard/bin/obsidian doctor` after building. The Linux archives still depend on compatible system libraries.

## Learn and inspect

- [Five-minute tutorials](docs/quickstart.md)
- [Core SDK reference](docs/sdk.md)
- [Natural Mode grammar](docs/natural.md)
- [Offline analyzer rules](docs/intelligence.md)
- [Tested project starters](docs/templates.md)
- [Error codes](docs/errors.md)
- [Architecture](docs/architecture.md)
- [Benchmarks with raw measurements](benchmarks/README.md)
- [Compatibility checks](docs/compatibility.md)
- [Security review](docs/security-review.md)
- [Honest implementation status](docs/implementation-status.md)
- [Release readiness](docs/release-readiness.md)

No account, paid API, telemetry or network connection is needed to run local code. Installing packages and calling network helpers are explicit actions. The project tools are MIT licensed; the interpreter retains its PSF license and notices in [NOTICE](NOTICE).
