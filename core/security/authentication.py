"""Password hashing and credential verification for PRIME OS security simulation."""

import hashlib
import secrets
from typing import Tuple


def generate_salt() -> str:
    """Generate a random cryptographic hex salt."""
    return secrets.token_hex(16)


def hash_password(password: str, salt: str) -> str:
    """Hash password with SHA-256 and unique salt.

    Educational implementation: safe for simulator demonstration.
    Never stores or logs plaintext passwords.
    """
    if not password:
        raise ValueError("Password cannot be empty.")
    salted = (salt + password).encode("utf-8")
    return hashlib.sha256(salted).hexdigest()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Verify password against salt and expected hash using constant-time comparison."""
    if not password or not salt or not expected_hash:
        return False
    computed = hash_password(password, salt)
    return secrets.compare_digest(computed, expected_hash)
