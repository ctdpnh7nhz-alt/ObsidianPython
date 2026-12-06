"""Standard-library security primitives; no custom cryptography."""

import base64
import hashlib
import hmac
import secrets


def secret_token(bytes_count=32):
    if not isinstance(bytes_count, int) or not 16 <= bytes_count <= 128:
        raise ValueError("bytes_count must be from 16 to 128")
    return secrets.token_urlsafe(bytes_count)


def hash_password(password, *, n=2**14, r=8, p=1):
    """Hash a password with scrypt and a fresh random salt."""
    if not isinstance(password, str) or not password:
        raise ValueError("password must be non-empty text")
    if (n, r, p) != (2**14, 8, 1):
        raise ValueError("custom scrypt parameters are not supported by this stable format")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    encoded_salt = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    encoded_digest = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return f"obsidian-scrypt$v=1$n={n},r={r},p={p}${encoded_salt}${encoded_digest}"


def verify_password(password, encoded):
    """Verify an Obsidian scrypt record; malformed records return False."""
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
    try:
        scheme, version, parameters, salt_text, digest_text = encoded.split("$")
        values = dict(item.split("=", 1) for item in parameters.split(","))
        if scheme != "obsidian-scrypt" or version != "v=1":
            return False
        n, r, p = int(values["n"]), int(values["r"]), int(values["p"])
        if (n, r, p) != (2**14, 8, 1):
            return False
        decode = lambda value: base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        salt, expected = decode(salt_text), decode(digest_text)
        if len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
        return hmac.compare_digest(actual, expected)
    except (ValueError, KeyError, TypeError):
        return False
