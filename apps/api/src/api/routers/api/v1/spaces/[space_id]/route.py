"""One Orbita in detail, its settings, and founding-member powers."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import delete

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import member_of, mod_of, space_of
from api.routers.api._hub import HUB
from api.routers.api._views import ChannelView, MemberView, SpaceDetail, SpacePatchResult, UserView
from db.accessors import agora_channel as channels_accessor
from db.accessors import agora_member as members_accessor
from db.accessors import agora_space as spaces_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_space import AgoraSpace

router = APIRouter()


class SpaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    description: str | None = Field(default=None, max_length=300)


def _user_view(row) -> UserView:
    return UserView(id=row.id, username=row.username, display_name=row.display_name, accent=row.accent)


@router.get("", operation_id="spaces_get", summary="Orbita detail")
async def get_space(space_id: str, user: CurrentUser, session: DbSession) -> SpaceDetail:
    space = await space_of(session, space_id)
    member = await member_of(session, space_id, user)
    channels = await channels_accessor.list_space(session, space_id)
    rows = await members_accessor.list_space(session, space_id)
    people = await users_accessor.get_many(session, [row.user_id for row in rows])
    return SpaceDetail(
        id=space.id,
        name=space.name,
        description=space.description,
        join_code=space.join_code,
        my_role=member.role,
        channels=[
            ChannelView(
                id=channel.id,
                name=channel.name,
                kind=channel.kind,
                topic=channel.topic,
                slowmode=channel.slowmode,
                position=channel.position,
            )
            for channel in channels
        ],
        members=[
            MemberView(
                user=_user_view(people[row.user_id])
                if row.user_id in people
                else UserView(id=row.user_id, username="", display_name="", accent=""),
                role=row.role,
                banned=row.banned,
                joined_at=row.joined_at.isoformat(),
            )
            for row in rows
        ],
    )


@router.patch("", operation_id="spaces_update", summary="Rename or describe an Orbita")
async def update_space(space_id: str, payload: SpaceUpdate, user: CurrentUser, session: DbSession) -> SpacePatchResult:
    space = await space_of(session, space_id)
    await mod_of(session, space_id, user)
    if payload.name is not None:
        space.name = payload.name
    if payload.description is not None:
        space.description = payload.description
    space = await spaces_accessor.add(session, space)
    await HUB.notify_space(space_id, {"type": "space_updated", "space_id": space_id})
    return SpacePatchResult(id=space.id, name=space.name, description=space.description)


@router.delete("", operation_id="spaces_delete", summary="Dissolve an Orbita")
async def delete_space(space_id: str, user: CurrentUser, session: DbSession) -> dict[str, bool]:
    space = await space_of(session, space_id)
    if space.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo chi ha fondato l'Orbita può farlo")
    rows = await members_accessor.list_space(session, space_id)
    for row in rows:
        await members_accessor.drop(session, row)
    channels = await channels_accessor.list_space(session, space_id)
    for channel in channels:
        await channels_accessor.drop(session, channel)
    await HUB.notify_space(space_id, {"type": "space_deleted", "space_id": space_id})
    await session.exec(delete(AgoraSpace).where(AgoraSpace.id == space.id))
    await session.commit()
    return {"ok": True}
