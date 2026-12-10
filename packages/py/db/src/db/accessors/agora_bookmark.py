"""Reads and writes for :class:`AgoraBookmark`."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_bookmark import AgoraBookmark


async def for_user(session: AsyncSession, user_id: str) -> list[AgoraBookmark]:
    return list(
        (
            await session.exec(
                select(AgoraBookmark).where(AgoraBookmark.user_id == user_id).order_by(AgoraBookmark.created_at.desc())
            )
        ).all()
    )


async def get(session: AsyncSession, user_id: str, message_id: str) -> AgoraBookmark | None:
    return (
        await session.exec(
            select(AgoraBookmark).where(AgoraBookmark.user_id == user_id, AgoraBookmark.message_id == message_id)
        )
    ).first()


async def add(session: AsyncSession, bookmark: AgoraBookmark) -> AgoraBookmark:
    session.add(bookmark)
    await session.commit()
    await session.refresh(bookmark)
    return bookmark


async def drop(session: AsyncSession, bookmark: AgoraBookmark) -> None:
    await session.delete(bookmark)
    await session.commit()
