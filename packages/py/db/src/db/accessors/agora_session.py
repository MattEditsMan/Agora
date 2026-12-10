"""Reads and writes for :class:`AgoraSession`."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_session import AgoraSession


async def get(session: AsyncSession, token: str) -> AgoraSession | None:
    return (await session.exec(select(AgoraSession).where(AgoraSession.token == token))).first()


async def add(session: AsyncSession, user_id: str) -> AgoraSession:
    row = AgoraSession(user_id=user_id)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def drop(session: AsyncSession, token: str) -> None:
    row = await get(session, token)
    if row is not None:
        await session.delete(row)
        await session.commit()
