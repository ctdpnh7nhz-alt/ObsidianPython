# Implementation status

| Component | State | Evidence or limit |
| --- | --- | --- |
| CPython Linux Standard/Lite | Implemented and tested on one Linux x86-64 host | Original 3.14.10 build and tests; see release readiness |
| ObsidianExplain and CLI | Implemented and tested | Offline deterministic rules and command tests |
| Easy SDK, SQLite records, local server | Implemented and tested | Small functional tests; server is development only |
| Natural `.obs` translator | Experimental, tested on supported grammar | Loops, functions, source maps and conservative name validation; no LSP or incremental parser |
| AST analyzer and security scan | Experimental, tested on 12 rule families | File/project scans and local import cycles; no type inference or mass refactoring |
| OPM environment/install/remove/lock/restore/repair/SBOM | Experimental and tested for local wheels | Lock format has exact versions but no artifact hashes; update, advisory scanning and replace are not implemented |
| Script, server and database project starters | Experimental and tested | Generated projects run their own tests; larger roadmap templates are planned |
| AI, graphics, games, studio, cloud, enterprise | Planned | No model, GUI or game engine is bundled or claimed |
| Windows/macOS/ARM distributions | Not implemented | Portable CLI CI passed on Windows x86-64, macOS ARM64 and Linux ARM64 using host CPython; runtime builds unverified |
| Public release security review | Blocked by external audit and wider testing | No production-ready claim |

The V3 work grows one vertical slice at a time. README badges describe facts, not a fictional release status.
