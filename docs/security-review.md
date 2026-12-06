# Security review: V3 engineering prototype

Reviewed scope: Easy helpers, Natural translator, local development server, SQLite document table, package commands, error display. This is a review of known design choices and local tests, not an external audit.

| Surface | Current control | Remaining risk |
| --- | --- | --- |
| Running scripts | Explicit `obsidian run`; translator does not execute during `translate` or `check` | Scripts run with normal OS permissions; `.obs` is not a sandbox |
| Package install | Project venv by default, pip subprocess argument list, rejected pip flags/URLs in the first CLI slice, optional offline wheelhouse | pip packages execute installer code; offline wheel contents are not independently verified by OPM |
| SQLite | Parameterized values and restricted table names | JSON document table is not a general schema/migration engine |
| Local HTTP | Loopback binding only, fixed routes, escaped page text, no-store, nosniff | Built-in development server is not hardened for public deployment |
| Error display | Heuristics redact common key/value and token shapes, including appended traceback | Unknown secrets in arbitrary strings may still be exposed; inspect logs before sharing |
| HTTP JSON helper | HTTPS only, TLS verification through Python defaults, no redirects, response size cap | Call only with trusted URLs; untrusted URLs may reach internal hosts through DNS and need a separate SSRF-safe client |
| Runtime | Unmodified supported CPython 3.14.10; pinned source | Binary needs compatible host libraries; full upstream/security suite not run |

No hidden telemetry or automatic source upload exists in these modules. Production authentication, authorization, hardened network clients, package signature policy and supply-chain audit are not implemented. Report security issues privately as described in [SECURITY.md](../SECURITY.md).
