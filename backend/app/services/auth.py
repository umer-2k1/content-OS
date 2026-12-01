"""Authentication service. HTTP-free so it can be unit tested directly."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    hash_pin,
    hash_token,
    needs_rehash,
    new_refresh_token,
    refresh_expiry,
    verify_pin,
)
from app.models.user import Session, User


class AuthError(Exception):
    """Raised for every failed login path. The API maps it to one response shape."""

    def __init__(self, code: str, message: str, *, locked_until: datetime | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.locked_until = locked_until


async def ensure_owner(session: AsyncSession) -> User:
    """Creates the single owner on first boot from OWNER_PIN. Idempotent."""
    existing = (await session.scalars(select(User).limit(1))).first()
    if existing:
        return existing

    if not settings.owner_pin:
        raise AuthError("owner_not_configured", "OWNER_PIN is not set")

    user = User(
        email=settings.owner_email or None,
        pin_hash=hash_pin(settings.owner_pin),
        display_name="Owner",
        timezone=settings.owner_timezone,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def _get_owner(session: AsyncSession) -> User:
    user = (await session.scalars(select(User).limit(1))).first()
    if user is None:
        return await ensure_owner(session)
    return user


def _locked(user: User) -> bool:
    return user.locked_until is not None and user.locked_until > datetime.now(UTC)


async def authenticate(
    session: AsyncSession,
    pin: str,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, Session, str]:
    """Verifies the PIN and opens a session. Returns (user, session row, raw refresh).

    Failure modes are deliberately indistinguishable to the caller except for lockout,
    which must be visible so the owner is not confused by silent rejection.
    """
    user = await _get_owner(session)

    if _locked(user):
        raise AuthError(
            "pin_locked",
            "Too many attempts. Try again later.",
            locked_until=user.locked_until,
        )

    if not verify_pin(pin, user.pin_hash):
        user.failed_pin_attempts += 1
        if user.failed_pin_attempts >= settings.pin_max_attempts:
            user.locked_until = datetime.now(UTC) + timedelta(minutes=settings.pin_lockout_minutes)
            user.failed_pin_attempts = 0
            await session.commit()
            raise AuthError(
                "pin_locked",
                "Too many attempts. Try again later.",
                locked_until=user.locked_until,
            )
        await session.commit()
        raise AuthError("invalid_pin", "Incorrect PIN")

    # success: reset counters, upgrade the hash if parameters changed
    user.failed_pin_attempts = 0
    user.locked_until = None
    if needs_rehash(user.pin_hash):
        user.pin_hash = hash_pin(pin)

    raw_refresh, refresh_hash = new_refresh_token()
    db_session = Session(
        user_id=user.id,
        refresh_token_hash=refresh_hash,
        user_agent=(user_agent or "")[:400] or None,
        ip_address=ip_address,
        device_label=_device_label(user_agent),
        expires_at=refresh_expiry(),
        last_seen_at=datetime.now(UTC),
    )
    session.add(db_session)
    await session.commit()
    await session.refresh(db_session)
    return user, db_session, raw_refresh


async def rotate_session(session: AsyncSession, raw_refresh: str) -> tuple[User, Session, str]:
    """Refresh-token rotation: the old hash is replaced, so a stolen token dies on use."""
    token_hash = hash_token(raw_refresh)
    row = (
        await session.scalars(
            select(Session).where(Session.refresh_token_hash == token_hash).limit(1)
        )
    ).first()

    now = datetime.now(UTC)
    if row is None or row.revoked_at is not None or row.expires_at <= now:
        raise AuthError("invalid_refresh", "Session expired. Sign in again.")

    user = await session.get(User, row.user_id)
    if user is None or not user.is_active:
        raise AuthError("invalid_refresh", "Session expired. Sign in again.")

    raw_new, new_hash = new_refresh_token()
    row.refresh_token_hash = new_hash
    row.last_seen_at = now
    row.expires_at = refresh_expiry()
    await session.commit()
    return user, row, raw_new


async def revoke_session(session: AsyncSession, session_id) -> None:
    """Sign out one device. Idempotent: already-revoked rows are a no-op."""
    row = await session.get(Session, session_id)
    if row and row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)
        await session.commit()


async def revoke_all_sessions(session: AsyncSession, user_id) -> int:
    rows = (
        await session.scalars(
            select(Session).where(Session.user_id == user_id, Session.revoked_at.is_(None))
        )
    ).all()
    now = datetime.now(UTC)
    for row in rows:
        row.revoked_at = now
    await session.commit()
    return len(rows)


async def change_pin(session: AsyncSession, user: User, current_pin: str, new_pin: str) -> None:
    """Rotating the PIN invalidates every existing session, by design."""
    if not verify_pin(current_pin, user.pin_hash):
        raise AuthError("invalid_pin", "Incorrect PIN")
    if len(new_pin) != 6 or not new_pin.isdigit():
        raise AuthError("invalid_pin", "PIN must be 6 digits")

    user.pin_hash = hash_pin(new_pin)
    await session.commit()
    await revoke_all_sessions(session, user.id)


def _device_label(user_agent: str | None) -> str | None:
    """Cheap, good-enough device naming for the session list."""
    if not user_agent:
        return None
    ua = user_agent.lower()
    if "iphone" in ua:
        return "iPhone"
    if "ipad" in ua:
        return "iPad"
    if "android" in ua:
        return "Android"
    if "macintosh" in ua or "mac os" in ua:
        return "Mac"
    if "windows" in ua:
        return "Windows"
    if "linux" in ua:
        return "Linux"
    return "Unknown device"
