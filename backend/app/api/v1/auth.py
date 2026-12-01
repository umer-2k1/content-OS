"""Auth routes. The PIN is the only credential the owner ever types."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.deps import ACCESS_COOKIE, REFRESH_COOKIE, AuthContext, get_auth_context
from app.core.security import create_access_token
from app.schemas.auth import ChangePinRequest, MeResponse, PinRequest, SessionInfo, UserInfo
from app.services import auth as auth_service

router = APIRouter(prefix="/auth")

_ACCESS_MAX_AGE = settings.access_token_ttl_minutes * 60
_REFRESH_MAX_AGE = settings.refresh_token_ttl_days * 24 * 60 * 60


def _set_cookies(response: Response, access: str, refresh: str) -> None:
    """httpOnly, SameSite=Lax: the SPA never sees the tokens.

    Secure is on in production only, so local http development works.
    """
    secure = settings.is_production
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        max_age=_ACCESS_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=_REFRESH_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )


def _clear_cookies(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")


def _auth_error(exc: auth_service.AuthError) -> HTTPException:
    status_code = (
        status.HTTP_423_LOCKED
        if exc.code == "pin_locked"
        else status.HTTP_401_UNAUTHORIZED
        if exc.code in {"invalid_pin", "invalid_refresh"}
        else status.HTTP_400_BAD_REQUEST
    )
    detail: dict = {"code": exc.code, "message": exc.message}
    if exc.locked_until:
        detail["locked_until"] = exc.locked_until.isoformat()
    return HTTPException(status_code=status_code, detail={"error": detail})


@router.post("/pin", status_code=status.HTTP_204_NO_CONTENT)
async def login(
    payload: PinRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_session),
) -> Response:
    try:
        user, session_row, refresh = await auth_service.authenticate(
            db,
            payload.pin,
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
        )
    except auth_service.AuthError as exc:
        raise _auth_error(exc) from exc

    access = create_access_token(str(user.id), str(session_row.id))
    # the raw refresh token lives only in the cookie; the row keeps its hash
    _set_cookies(response, access, refresh)
    response.status_code = status.HTTP_204_NO_CONTENT
    response.headers["X-Session-Id"] = str(session_row.id)
    return response


@router.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_session),
) -> Response:
    raw = request.cookies.get(REFRESH_COOKIE)
    if not raw:
        _clear_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": {"code": "invalid_refresh", "message": "No refresh token"}},
        )

    try:
        user, session_row, new_refresh = await auth_service.rotate_session(db, raw)
    except auth_service.AuthError as exc:
        _clear_cookies(response)
        raise _auth_error(exc) from exc

    access = create_access_token(str(user.id), str(session_row.id))
    _set_cookies(response, access, new_refresh)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    await auth_service.revoke_session(db, context.session_id)
    _clear_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=MeResponse)
async def me(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> MeResponse:
    rows = (
        await db.scalars(
            select(auth_service.Session)
            .where(
                auth_service.Session.user_id == context.user.id,
                auth_service.Session.revoked_at.is_(None),
                auth_service.Session.expires_at > datetime.now(UTC),
            )
            .order_by(auth_service.Session.created_at.desc())
        )
    ).all()

    sessions = [
        SessionInfo(
            id=row.id,
            device_label=row.device_label,
            ip_address=row.ip_address,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
            expires_at=row.expires_at,
            is_current=row.id == context.session_id,
        )
        for row in rows
    ]
    return MeResponse(user=UserInfo.model_validate(context.user), sessions=sessions)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device(
    session_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    row = await db.get(auth_service.Session, session_id)
    if row is None or row.user_id != context.user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "not_found", "message": "Session not found"}},
        )
    await auth_service.revoke_session(db, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/pin", status_code=status.HTTP_204_NO_CONTENT)
async def change_pin(
    payload: ChangePinRequest,
    response: Response,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    try:
        await auth_service.change_pin(db, context.user, payload.pin, payload.new_pin)
    except auth_service.AuthError as exc:
        raise _auth_error(exc) from exc
    _clear_cookies(response)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
