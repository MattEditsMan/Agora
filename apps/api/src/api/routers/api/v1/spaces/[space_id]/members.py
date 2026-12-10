"""Membership administration: roles, expulsions, re-entry bans."""

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import member_of, mod_of, space_of
from api.routers.api._hub import HUB
from api.routers.api._views import ExpelResult, MemberView, RoleResult, UserView
from db.accessors import agora_member as members_accessor
from db.accessors import agora_user as users_accessor

router = APIRouter()


class RoleUpdate(BaseModel):
    role: str


def _user_view(row) -> UserView:
    return UserView(id=row.id, username=row.username, display_name=row.display_name, accent=row.accent)


@router.get("", operation_id="members_list", summary="Orbita members")
async def list_members(space_id: str, user: CurrentUser, session: DbSession) -> list[MemberView]:
    await member_of(session, space_id, user)
    rows = await members_accessor.list_space(session, space_id)
    people = await users_accessor.get_many(session, [row.user_id for row in rows])
    return [
        MemberView(
            user=_user_view(people[row.user_id])
            if row.user_id in people
            else UserView(id=row.user_id, username="", display_name="", accent=""),
            role=row.role,
            banned=row.banned,
            joined_at=row.joined_at.isoformat(),
        )
        for row in rows
    ]


@router.patch("/{target_id}", operation_id="members_set_role", summary="Change a member's role")
async def set_role(space_id: str, target_id: str, payload: RoleUpdate, user: CurrentUser, session: DbSession) -> RoleResult:
    space = await space_of(session, space_id)
    if space.owner_id != user.id or payload.role not in ("mod", "member"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo chi ha fondato l'Orbita può cambiare i ruoli")
    target = await members_accessor.get(session, space_id, target_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membro inesistente")
    target.role = payload.role
    target = await members_accessor.save(session, target)
    await HUB.notify_space(space_id, {"type": "member_updated", "space_id": space_id, "user_id": target_id})
    return RoleResult(user_id=target_id, role=target.role)


@router.delete("/{target_id}", operation_id="members_expel", summary="Expel a member, optionally for good")
async def expel(
    space_id: str,
    target_id: str,
    user: CurrentUser,
    session: DbSession,
    ban: bool = Query(default=False),
) -> ExpelResult:
    await mod_of(session, space_id, user)
    space = await space_of(session, space_id)
    if target_id == space.owner_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Il fondatore non può essere espulso")
    target = await members_accessor.get(session, space_id, target_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membro inesistente")
    if ban:
        target.banned = True
        target.role = "member"
        await members_accessor.save(session, target)
    else:
        await members_accessor.drop(session, target)
    for connection in HUB.connections_of(target_id):
        connection.spaces.discard(space_id)
        connection.channels.clear()
    await HUB.send_to_user(target_id, {"type": "expelled", "space_id": space_id, "banned": ban})
    await HUB.notify_space(space_id, {"type": "member_updated", "space_id": space_id, "user_id": target_id})
    return ExpelResult(user_id=target_id, banned=ban)
