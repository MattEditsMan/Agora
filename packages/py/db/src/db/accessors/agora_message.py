"""Reads and writes for :class:`AgoraMessage`."""

from datetime import UTC, datetime

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_message import AgoraMessage


async def get(session: AsyncSession, message_id: str) -> AgoraMessage | None:
    return await session.get(AgoraMessage, message_id)


async def page(session: AsyncSession, channel_id: str, before: datetime | None, limit: int) -> list[AgoraMessage]:
    query = select(AgoraMessage).where(AgoraMessage.channel_id == channel_id, AgoraMessage.thread_root_id == None)  # noqa: E711
    if before is not None:
        query = query.where(AgoraMessage.created_at < before)
    query = query.order_by(AgoraMessage.created_at.desc()).limit(limit)
    return list((await session.exec(query)).all())


async def thread(session: AsyncSession, root_id: str) -> list[AgoraMessage]:
    return list(
        (
            await session.exec(
                select(AgoraMessage).where(AgoraMessage.thread_root_id == root_id).order_by(AgoraMessage.created_at)
            )
        ).all()
    )


async def reply_counts(session: AsyncSession, channel_id: str) -> dict[str, int]:
    rows = (
        await session.exec(
            select(AgoraMessage.thread_root_id)
            .where(AgoraMessage.channel_id == channel_id, AgoraMessage.thread_root_id != None)  # noqa: E711
        )
    ).all()
    counts: dict[str, int] = {}
    for row in rows:
        if row:
            counts[row] = counts.get(row, 0) + 1
    return counts


async def last_at(session: AsyncSession, channel_id: str, author_id: str) -> datetime | None:
    row = (
        await session.exec(
            select(AgoraMessage)
            .where(
                AgoraMessage.channel_id == channel_id,
                AgoraMessage.author_id == author_id,
                AgoraMessage.thread_root_id == None,  # noqa: E711
            )
            .order_by(AgoraMessage.created_at.desc())
            .limit(1)
        )
    ).first()
    return row.created_at if row else None


async def add(session: AsyncSession, message: AgoraMessage) -> AgoraMessage:
    session.add(message)
    await session.commit()
    await session.refresh(message)
    return message


async def save(session: AsyncSession, message: AgoraMessage) -> AgoraMessage:
    session.add(message)
    await session.commit()
    await session.refresh(message)
    return message
