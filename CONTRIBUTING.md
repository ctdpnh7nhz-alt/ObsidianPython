# Contributing

Open an issue with a minimal `.py` reproducer, Python version, OS, expected output and actual output. Run `python3 -m unittest discover -s tests -v` and `obsidian check` on changed examples. Changes to the interpreter itself require relevant upstream CPython tests, security review and benchmark evidence before acceptance. Keep fixes deterministic and offline, and add a regression test for every confirmed bug. Do not copy other projects' code without attribution and license review.
