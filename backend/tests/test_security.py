"""Security primitive tests. No database, no network."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core import security
from app.core.config import settings


def test_pin_hash_is_not_reversible() -> None:
    hashed = security.hash_pin("252525")
    assert hashed != "252525"
    assert hashed.startswith("$argon2id$")


def test_verify_pin_accepts_correct_and_rejects_wrong() -> None:
    hashed = security.hash_pin("252525")
    assert security.verify_pin("252525", hashed) is True
    assert security.verify_pin("252526", hashed) is False


def test_verify_pin_survives_garbage_hash() -> None:
    """A corrupted hash must fail closed, not raise."""
    assert security.verify_pin("252525", "not-a-hash") is False


def test_access_token_roundtrip() -> None:
    token = security.create_access_token("user-1", "session-1")
    claims = security.decode_access_token(token)
    assert claims is not None
    assert claims["sub"] == "user-1"
    assert claims["sid"] == "session-1"
    assert claims["typ"] == "access"


def test_expired_token_is_rejected() -> None:
    payload = {
        "sub": "user-1",
        "sid": "session-1",
        "exp": int((datetime.now(UTC) - timedelta(minutes=1)).timestamp()),
    }
    expired = jwt.encode(payload, settings.secret_key, algorithm=security.JWT_ALGORITHM)
    assert security.decode_access_token(expired) is None


def test_token_signed_with_other_secret_is_rejected() -> None:
    forged = jwt.encode({"sub": "attacker"}, "another-secret-key-that-is-long-enough", algorithm="HS256")
    assert security.decode_access_token(forged) is None


def test_refresh_token_is_random_and_hashed() -> None:
    first, first_hash = security.new_refresh_token()
    second, second_hash = security.new_refresh_token()
    assert first != second
    assert first_hash == security.hash_token(first)
    assert len(first_hash) == 64
    assert first_hash != first


@pytest.mark.parametrize("pin", ["000000", "123456", "999999"])
def test_hash_is_unique_per_call(pin: str) -> None:
    """Argon2 salts every hash, so identical PINs must not collide."""
    assert security.hash_pin(pin) != security.hash_pin(pin)
