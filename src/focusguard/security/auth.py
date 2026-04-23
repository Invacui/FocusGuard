"""Authentication helpers for FocusGuard."""

from __future__ import annotations

import hashlib
import hmac
import secrets


# Create a random salt for password hashing.
def new_salt(length: int = 16) -> bytes:
    """Return a new cryptographic salt."""
    return secrets.token_bytes(length)


# Hash password with PBKDF2-HMAC-SHA256.
def hash_password(password: str, salt: bytes, rounds: int = 210_000) -> bytes:
    """Derive a password hash using PBKDF2."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)


# Verify password against expected hash using constant-time compare.
def verify_password(password: str, salt: bytes, expected_hash: bytes) -> bool:
    """Return True when password matches expected hash."""
    candidate = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, expected_hash)


# Hash PAT token for storage (non-reversible).
def hash_pat(pat: str) -> str:
    """Return a stable hex digest of PAT value."""
    return hashlib.sha256(pat.encode("utf-8")).hexdigest()

