"""Reads and writes for :class:`AgoraUser`."""

from sqlalchemy import String, cast, or_
from sqlalchemy import func
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_user import AgoraUser


async def get_by_username(session: AsyncSession, username: str) -> AgoraUser | None:
    return (await session.exec(select(AgoraUser).where(func.lower(AgoraUser.username) == username.lower()))).first()


async def get(session: AsyncSession, user_id: str) -> AgoraUser | None:
    return await session.get(AgoraUser, user_id)


async def get_many(session: AsyncSession, user_ids: list[str]) -> dict[str, AgoraUser]:
    if not user_ids:
        return {}
    rows = (await session.exec(select(AgoraUser).where(cast(AgoraUser.id, String).in_(user_ids)))).all()
    return {row.id: row for row in rows}


async def search(session: AsyncSession, query: str, limit: int = 10) -> list[AgoraUser]:
    pattern = f"%{query.lower()}%"
    return list(
        (
            await session.exec(
                select(AgoraUser)
                .where(or_(func.lower(AgoraUser.username).like(pattern), func.lower(AgoraUser.display_name).like(pattern)))
                .limit(limit)
            )
        ).all()
    )


async def add(session: AsyncSession, user: AgoraUser) -> AgoraUser:
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user
