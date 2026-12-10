"""Reads and writes for :class:`AgoraReminder`."""

from datetime import UTC, datetime

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_reminder import AgoraReminder


async def for_user(session: AsyncSession, user_id: str) -> list[AgoraReminder]:
    return list(
        (
            await session.exec(
                select(AgoraReminder).where(AgoraReminder.user_id == user_id).order_by(AgoraReminder.due_at)
            )
        ).all()
    )


async def due(session: AsyncSession, now: datetime, limit: int = 50) -> list[AgoraReminder]:
    return list(
        (
            await session.exec(
                select(AgoraReminder)
                .where(AgoraReminder.due_at <= now, AgoraReminder.delivered == False)  # noqa: E712
                .order_by(AgoraReminder.due_at)
                .limit(limit)
            )
        ).all()
    )


async def add(session: AsyncSession, reminder: AgoraReminder) -> AgoraReminder:
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


async def save(session: AsyncSession, reminder: AgoraReminder) -> AgoraReminder:
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


async def drop(session: AsyncSession, reminder: AgoraReminder) -> None:
    await session.delete(reminder)
    await session.commit()


def utcnow() -> datetime:
    return datetime.now(UTC)
