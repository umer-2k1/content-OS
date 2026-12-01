"""Request dependencies: the current session and the current owner."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.security import decode_access_token
from app.models.user import Session, User

ACCESS_COOKIE = "co_access"
REFRESH_COOKIE = "co_refresh"


@dataclass
class AuthContext:
    user: User
    session: Session
    session_id: uuid.UUID


def _unauthorized(message: str = "Not authenticated") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"error": {"code": "unauthorized", "message": message}},
    )


async def get_auth_context(
    db: AsyncSession = Depends(get_session),
    access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE),
    authorization: str | None = Header(default=None),
) -> AuthContext:
    """Accepts the httpOnly cookie (browser) or a Bearer header (tooling).

    The session row is re-checked on every request, so revoking a device takes effect
    immediately rather than at token expiry.
    """
    token = access_token
    if token is None and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise _unauthorized()

    claims = decode_access_token(token)
    if not claims or claims.get("typ") != "access":
        raise _unauthorized("Session expired")

    try:
        session_id = uuid.UUID(claims["sid"])
        user_id = uuid.UUID(claims["sub"])
    except (KeyError, ValueError):
        raise _unauthorized("Malformed token") from None

    session_row = await db.get(Session, session_id)
    if session_row is None or session_row.revoked_at is not None:
        raise _unauthorized("Session revoked")
    if session_row.user_id != user_id:
        raise _unauthorized("Session mismatch")

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Account inactive")

    return AuthContext(user=user, session=session_row, session_id=session_id)


async def get_current_user(context: AuthContext = Depends(get_auth_context)) -> User:
    return context.user
