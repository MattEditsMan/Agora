"""Orbite: the spaces a person belongs to, and creating new ones."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._views import SpaceSummary, UserView
from db.accessors import agora_channel as channels_accessor
from db.accessors import agora_member as members_accessor
from db.accessors import agora_space as spaces_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_channel import AgoraChannel
from db.models.agora_member import AgoraMember
from db.models.agora_space import AgoraSpace

router = APIRouter()


class SpaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=300)


def _summary(space: AgoraSpace, role: str, owner: UserView | None) -> SpaceSummary:
    return SpaceSummary(
        id=space.id,
        name=space.name,
        description=space.description,
        join_code=space.join_code,
        role=role,
        owner=owner,
        created_at=space.created_at.isoformat(),
    )


@router.get("", operation_id="spaces_list", summary="My Orbitae")
async def list_spaces(user: CurrentUser, session: DbSession) -> list[SpaceSummary]:
    spaces = await spaces_accessor.for_user(session, user.id)
    result = []
    for space in spaces:
        rows = await members_accessor.list_space(session, space.id)
        mine = next((row for row in rows if row.user_id == user.id), None)
        owner_row = next((row for row in rows if row.role == "owner"), None)
        owner_user = await users_accessor.get(session, owner_row.user_id) if owner_row else None
        owner = (
            UserView(
                id=owner_user.id, username=owner_user.username, display_name=owner_user.display_name, accent=owner_user.accent
            )
            if owner_user
            else None
        )
        result.append(_summary(space, mine.role if mine else "member", owner))
    return result


@router.post("", operation_id="spaces_create", summary="Found a new Orbita")
async def create_space(payload: SpaceCreate, user: CurrentUser, session: DbSession) -> SpaceSummary:
    space = AgoraSpace(name=payload.name, description=payload.description, owner_id=user.id)
    space = await spaces_accessor.add(session, space)
    await members_accessor.add(session, AgoraMember(space_id=space.id, user_id=user.id, role="owner"))
    await channels_accessor.add(session, AgoraChannel(space_id=space.id, name="piazza", kind="text", position=0))
    await channels_accessor.add(session, AgoraChannel(space_id=space.id, name="tavola rotonda", kind="voice", position=1))
    owner = UserView(id=user.id, username=user.username, display_name=user.display_name, accent=user.accent)
    return _summary(space, "owner", owner)
