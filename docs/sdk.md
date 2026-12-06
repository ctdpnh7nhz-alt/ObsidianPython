# Core SDK

Import only the helpers a program uses: `from obsidian_sdk import show, write_json`. Importing ObsidianPython never changes builtins or the global namespace. The core SDK has no third-party dependencies.

## Easy commands

- `show`, `ask` and `repeat` handle small terminal tasks.
- `save` atomically replaces UTF-8 text and `load` reads it.
- `random_numbers` creates pseudorandom learning data; it is not for passwords.
- `get_json` reads a size-limited response from an explicit HTTPS URL, rejects embedded credentials and does not follow redirects.

## Data and files

- `read_json` and `write_json` use UTF-8 and strict JSON numbers.
- `read_csv` and `write_csv` use dictionaries. Use Python's streaming `csv` module for large data.
- `file_hash` streams SHA-256 by default and rejects MD5 and SHA-1.
- `extract_zip` checks paths, expanded size, file count, duplicate destinations, encryption and symbolic links before extraction. It cannot protect against every filesystem race caused by another process changing the destination during extraction.

## Security

- `secret_token` uses Python's `secrets` module.
- `hash_password` and `verify_password` use the standard-library scrypt implementation with a random salt and a versioned record. They are intended for local apps. Production systems still need login rate limits, secure sessions and a reviewed password policy.

## Stateful tools

`Database` stores small JSON-compatible records in parameterized SQLite queries. It supports `create`, `add`, `all`, `get`, exact-field `find`, `update` and `delete`; reads have explicit limits. `Server` provides fixed GET pages and JSON routes bound to localhost for learning and tests. It escapes page text, adds restrictive browser headers and keeps request logging off unless explicitly enabled. Neither is presented as a full ORM or production web server.
