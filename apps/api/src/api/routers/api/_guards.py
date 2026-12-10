"""Guards shared by the v1 routes: membership and ownership checks."""

from fastapi import HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from db.accessors import agora_channel as channels_accessor
from db.accessors import agora_member as members_accessor
from db.accessors import agora_space as spaces_accessor
from db.models.agora_channel import AgoraChannel
from db.models.agora_member import AgoraMember
from db.models.agora_message import AgoraMessage
from db.models.agora_space import AgoraSpace
from db.models.agora_user import AgoraUser


async def member_of(session: AsyncSession, space_id: str, user: AgoraUser) -> AgoraMember:
    member = await members_accessor.get(session, space_id, user.id)
    if member is None or member.banned:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Non fai parte di questa Orbita")
    return member


async def mod_of(session: AsyncSession, space_id: str, user: AgoraUser) -> AgoraMember:
    member = await member_of(session, space_id, user)
    if member.role not in ("owner", "mod"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Serve un ruolo di moderazione")
    return member


async def channel_of(session: AsyncSession, channel_id: str) -> AgoraChannel:
    channel = await channels_accessor.get(session, channel_id)
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flusso inesistente")
    return channel


async def space_of(session: AsyncSession, space_id: str) -> AgoraSpace:
    space = await spaces_accessor.get(session, space_id)
    if space is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Orbita inesistente")
    return space


async def message_space_id(session: AsyncSession, message: AgoraMessage) -> str:
    channel = await channels_accessor.get(session, message.channel_id)
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flusso inesistente")
    return channel.space_id
