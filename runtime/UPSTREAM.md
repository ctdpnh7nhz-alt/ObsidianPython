# Upstream CPython source

The downloadable source ZIP contains `cpython-v3.14.10.tar.gz`, an unmodified `git archive` of official
`python/cpython` commit `b703b2c5e704341d61e367b9b940b77ed11dded0`.
It includes upstream tests, licenses and copyright notices. SHA-256:

`89fe0642e0de6ddb8b51bd9bfd84f38a799609110328e71868629049cf4c85ff`

The public Git repository omits this 31 MB archive to keep ordinary clones
small. The build script verifies the archive before extraction when present;
otherwise it clones the official GitHub tag and checks the exact commit. The
upstream source is not modified in either case.
