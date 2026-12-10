"""Reads and writes for :class:`AgoraSpace`."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_member import AgoraMember
from db.models.agora_space import AgoraSpace


async def get(session: AsyncSession, space_id: str) -> AgoraSpace | None:
    return await session.get(AgoraSpace, space_id)


async def get_by_join_code(session: AsyncSession, code: str) -> AgoraSpace | None:
    return (await session.exec(select(AgoraSpace).where(AgoraSpace.join_code == code))).first()


async def for_user(session: AsyncSession, user_id: str) -> list[AgoraSpace]:
    rows = (
        await session.exec(
            select(AgoraSpace).join(AgoraMember, AgoraMember.space_id == AgoraSpace.id).where(
                AgoraMember.user_id == user_id, AgoraMember.banned == False  # noqa: E712
            )
        )
    ).all()
    return list(rows)


async def add(session: AsyncSession, space: AgoraSpace) -> AgoraSpace:
    session.add(space)
    await session.commit()
    await session.refresh(space)
    return space
