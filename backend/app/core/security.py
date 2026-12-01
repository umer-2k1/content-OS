"""Security primitives: PIN hashing, token creation, token verification.

The PIN is only 6 digits, so online attempts are the real attack surface:
argon2id makes offline guessing expensive, lockout makes online guessing pointless.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher(time_cost=2, memory_cost=64 * 1024, parallelism=2)
JWT_ALGORITHM = "HS256"


def hash_pin(pin: str) -> str:
    """Argon2id hash. Never store the PIN itself."""
    return _hasher.hash(pin)


def verify_pin(pin: str, pin_hash: str) -> bool:
    """Constant-time comparison via argon2. Returns False on any mismatch."""
    try:
        return _hasher.verify(pin_hash, pin)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def needs_rehash(pin_hash: str) -> bool:
    """Argon2 parameters change over time; rehash opportunistically."""
    return _hasher.check_needs_rehash(pin_hash)


def create_access_token(user_id: str, session_id: str) -> str:
    """Short-lived bearer token bound to a session row."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "sid": session_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_ttl_minutes)).timestamp()),
        "typ": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Returns claims, or None when expired/invalid. Never raises to callers."""
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def new_refresh_token() -> tuple[str, str]:
    """Returns (raw token, sha256 hash). Only the hash is stored."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_token(raw)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def refresh_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days)
