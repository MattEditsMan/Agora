"""A registered person on Agora."""

import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


def new_id() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(UTC)


class AgoraUser(SQLModel, table=True):
    __tablename__ = "agora_user"

    id: str = Field(default_factory=new_id, primary_key=True)
    username: str = Field(unique=True, index=True)
    display_name: str
    password_hash: str
    accent: str = "terracotta"
    created_at: datetime = Field(default_factory=utcnow)
