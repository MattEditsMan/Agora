"""Signup, login and logout: the only routes that mint a session cookie."""

import re

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from api.routers.api._deps import (
    CurrentUser,
    DbSession,
    clear_session_cookie,
    hash_password,
    set_session_cookie,
    verify_password,
)
from db.accessors import agora_session as sessions_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_user import AgoraUser

router = APIRouter()

_USERNAME = re.compile(r"^[a-z0-9_]{3,24}$")


class Credentials(BaseModel):
    username: str
    password: str = Field(min_length=8, max_length=200)


class Signup(Credentials):
    display_name: str = Field(min_length=1, max_length=40)


class MeResponse(BaseModel):
    id: str
    username: str
    display_name: str
    accent: str


def _me(user: AgoraUser) -> MeResponse:
    return MeResponse(id=user.id, username=user.username, display_name=user.display_name, accent=user.accent)


@router.post("/signup", operation_id="auth_signup", summary="Create an account and sign in")
async def signup(payload: Signup, request: Request, response: Response, session: DbSession) -> MeResponse:
    if not _USERNAME.match(payload.username):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Nome utente: 3-24 caratteri, solo a-z, 0-9, _")
    if await users_accessor.get_by_username(session, payload.username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Nome utente già preso")
    user = AgoraUser(
        username=payload.username,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
    )
    user = await users_accessor.add(session, user)
    row = await sessions_accessor.add(session, user.id)
    set_session_cookie(request, response, row.token)
    return _me(user)


@router.post("/login", operation_id="auth_login", summary="Sign in")
async def login(payload: Credentials, request: Request, response: Response, session: DbSession) -> MeResponse:
    user = await users_accessor.get_by_username(session, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenziali sbagliate")
    row = await sessions_accessor.add(session, user.id)
    set_session_cookie(request, response, row.token)
    return _me(user)


@router.post("/logout", operation_id="auth_logout", summary="Sign out")
async def logout(request: Request, response: Response, session: DbSession) -> dict[str, bool]:
    token = request.cookies.get("agora_session")
    if token:
        await sessions_accessor.drop(session, token)
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/me", operation_id="auth_me", summary="Who am I")
async def me(user: CurrentUser) -> MeResponse:
    return _me(user)
