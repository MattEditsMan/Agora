"""Reads and writes for :class:`AgoraMember`."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.agora_member import AgoraMember


async def get(session: AsyncSession, space_id: str, user_id: str) -> AgoraMember | None:
    return (
        await session.exec(
            select(AgoraMember).where(AgoraMember.space_id == space_id, AgoraMember.user_id == user_id)
        )
    ).first()


async def list_space(session: AsyncSession, space_id: str) -> list[AgoraMember]:
    return list((await session.exec(select(AgoraMember).where(AgoraMember.space_id == space_id))).all())


async def spaces_of(session: AsyncSession, user_id: str) -> list[str]:
    rows = (await session.exec(select(AgoraMember.space_id).where(AgoraMember.user_id == user_id))).all()
    return [row for row in rows]


async def add(session: AsyncSession, member: AgoraMember) -> AgoraMember:
    session.add(member)
    await session.commit()
    await session.refresh(member)
    return member


async def save(session: AsyncSession, member: AgoraMember) -> AgoraMember:
    session.add(member)
    await session.commit()
    await session.refresh(member)
    return member


async def drop(session: AsyncSession, member: AgoraMember) -> None:
    await session.delete(member)
    await session.commit()
