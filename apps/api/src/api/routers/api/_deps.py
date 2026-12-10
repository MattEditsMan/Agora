"""Shared API plumbing: sessions, passwords, cookies, the current-user dependency."""

import hashlib
import hmac
import secrets
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, Response, WebSocket, status
from sqlalchemy import String, cast
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.accessors import agora_session as sessions_accessor
from db.accessors import agora_user as users_accessor
from db.engine import get_session_maker
from db.models.agora_user import AgoraUser

COOKIE_NAME = "agora_session"
_PBKDF2_ITERATIONS = 240_000


async def get_db() -> AsyncSession:
    async with get_session_maker().begin() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt_hex, digest_hex = stored.split("$")
        if scheme != "pbkdf2":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def _cookie_secure(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "")
    return request.url.scheme == "https" or forwarded.split(",")[0].strip() == "https"


def set_session_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=_cookie_secure(request),
        max_age=60 * 60 * 24 * 30,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


async def user_from_token(session: AsyncSession, token: str | None) -> AgoraUser | None:
    if not token:
        return None
    row = await sessions_accessor.get(session, token)
    if row is None:
        return None
    return await users_accessor.get(session, row.user_id)


async def current_user(request: Request, session: DbSession) -> AgoraUser:
    token = request.cookies.get(COOKIE_NAME)
    user = await user_from_token(session, token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Non autenticato")
    return user


CurrentUser = Annotated[AgoraUser, Depends(current_user)]


async def websocket_user(websocket: WebSocket, session: AsyncSession) -> AgoraUser | None:
    header = websocket.headers.get("cookie", "")
    token = None
    for part in header.split(";"):
        name, _, value = part.strip().partition("=")
        if name == COOKIE_NAME:
            token = value
            break
    return await user_from_token(session, token)


async def users_by_ids(session: AsyncSession, user_ids: list[str]) -> dict[str, AgoraUser]:
    if not user_ids:
        return {}
    rows = (await session.exec(select(AgoraUser).where(cast(AgoraUser.id, String).in_(user_ids)))).all()
    return {row.id: row for row in rows}
