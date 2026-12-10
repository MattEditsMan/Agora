"""Reads and writes for :class:`AgoraChannel`."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_channel import AgoraChannel


async def get(session: AsyncSession, channel_id: str) -> AgoraChannel | None:
    return await session.get(AgoraChannel, channel_id)


async def list_space(session: AsyncSession, space_id: str) -> list[AgoraChannel]:
    return list(
        (
            await session.exec(
                select(AgoraChannel).where(AgoraChannel.space_id == space_id).order_by(AgoraChannel.position)
            )
        ).all()
    )


async def add(session: AsyncSession, channel: AgoraChannel) -> AgoraChannel:
    session.add(channel)
    await session.commit()
    await session.refresh(channel)
    return channel


async def save(session: AsyncSession, channel: AgoraChannel) -> AgoraChannel:
    session.add(channel)
    await session.commit()
    await session.refresh(channel)
    return channel


async def drop(session: AsyncSession, channel: AgoraChannel) -> None:
    await session.delete(channel)
    await session.commit()
