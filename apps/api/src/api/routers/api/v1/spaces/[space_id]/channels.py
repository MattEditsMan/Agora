"""Flussi: the streams of an Orbita, text and voice tables alike."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import channel_of, member_of, mod_of
from api.routers.api._views import ChannelView, OkResult
from db.accessors import agora_channel as channels_accessor
from db.models.agora_channel import AgoraChannel

router = APIRouter()


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    kind: str = Field(default="text", pattern="^(text|voice)$")
    topic: str = Field(default="", max_length=200)


class ChannelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=40)
    topic: str | None = Field(default=None, max_length=200)
    slowmode: int | None = Field(default=None, ge=0, le=3600)


def _view(channel: AgoraChannel) -> ChannelView:
    return ChannelView(
        id=channel.id,
        name=channel.name,
        kind=channel.kind,
        topic=channel.topic,
        slowmode=channel.slowmode,
        position=channel.position,
    )


@router.get("", operation_id="channels_list", summary="Flussi of an Orbita")
async def list_channels(space_id: str, user: CurrentUser, session: DbSession) -> list[ChannelView]:
    await member_of(session, space_id, user)
    return [_view(channel) for channel in await channels_accessor.list_space(session, space_id)]


@router.post("", operation_id="channels_create", summary="Open a new Flusso")
async def create_channel(space_id: str, payload: ChannelCreate, user: CurrentUser, session: DbSession) -> ChannelView:
    await mod_of(session, space_id, user)
    existing = await channels_accessor.list_space(session, space_id)
    channel = AgoraChannel(
        space_id=space_id,
        name=payload.name.strip().lower().replace(" ", "-"),
        kind=payload.kind,
        topic=payload.topic,
        position=len(existing),
    )
    channel = await channels_accessor.add(session, channel)
    return _view(channel)


@router.patch("/{channel_id}", operation_id="channels_update", summary="Tune a Flusso")
async def update_channel(
    space_id: str, channel_id: str, payload: ChannelUpdate, user: CurrentUser, session: DbSession
) -> ChannelView:
    await mod_of(session, space_id, user)
    channel = await channel_of(session, channel_id)
    if channel.space_id != space_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flusso inesistente")
    if payload.name is not None:
        channel.name = payload.name.strip().lower().replace(" ", "-")
    if payload.topic is not None:
        channel.topic = payload.topic
    if payload.slowmode is not None:
        channel.slowmode = payload.slowmode
    channel = await channels_accessor.save(session, channel)
    return _view(channel)


@router.delete("/{channel_id}", operation_id="channels_delete", summary="Close a Flusso")
async def delete_channel(space_id: str, channel_id: str, user: CurrentUser, session: DbSession) -> OkResult:
    await mod_of(session, space_id, user)
    channel = await channel_of(session, channel_id)
    if channel.space_id != space_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flusso inesistente")
    await channels_accessor.drop(session, channel)
    return OkResult()
