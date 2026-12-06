"""Small, predictable helpers. Regular Python programs are unaffected."""

import json
import os
import random
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


def show(*values, sep=" ", end="\n", file=None):
    """Print values. For advanced formatting, use the normal Python print()."""
    print(*values, sep=sep, end=end, file=file)


def ask(prompt=""):
    """Read one line from the terminal."""
    return input(prompt)


def repeat(count, action, *args, **kwargs):
    """Call an action count times; return None instead of storing all results."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("repeat count must be a nonnegative integer")
    if not callable(action):
        raise TypeError("repeat action must be callable")
    for _ in range(count):
        action(*args, **kwargs)


def save(path, text, *, encoding="utf-8"):
    """Atomically replace a text file in an existing folder; return its path."""
    destination = Path(path)
    if not isinstance(text, str):
        raise TypeError("save expects text; encode binary data explicitly")
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding=encoding, dir=destination.parent,
                                         prefix=".obsidian-", delete=False) as file:
            temp = file.name
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, destination)
    finally:
        if temp is not None and os.path.exists(temp):
            os.unlink(temp)
    return destination


def load(path, *, encoding="utf-8"):
    """Read a text file."""
    return Path(path).read_text(encoding=encoding)


def random_numbers(low, high, count, *, seed=None):
    """Generate ordinary pseudorandom integers; never use for passwords."""
    if isinstance(count, bool) or not isinstance(count, int) or not 0 <= count <= 100_000:
        raise ValueError("count must be an integer from 0 to 100000")
    if not isinstance(low, int) or not isinstance(high, int) or low > high:
        raise ValueError("low and high must be ordered integers")
    rng = random.Random(seed)
    return [rng.randint(low, high) for _ in range(count)]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None


def get_json(url, *, timeout=10, max_bytes=2_000_000):
    """Fetch JSON from an explicitly trusted HTTPS URL, without redirects."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("get_json needs an HTTPS URL without embedded credentials")
    if not 0 < timeout <= 120 or not 0 < max_bytes <= 20_000_000:
        raise ValueError("timeout or response limit is outside the supported range")
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "ObsidianPython/0.3"})
    with build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
        content = response.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise ValueError("JSON response exceeds max_bytes")
        return json.loads(content.decode("utf-8"))
