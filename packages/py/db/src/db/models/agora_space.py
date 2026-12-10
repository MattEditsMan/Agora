"""An Orbita: a community space, Agora's answer to a server."""

import secrets
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


def new_join_code() -> str:
    return secrets.token_hex(3)


class AgoraSpace(SQLModel, table=True):
    __tablename__ = "agora_space"

    id: str = Field(default_factory=new_id, primary_key=True)
    name: str
    description: str = ""
    owner_id: str = Field(index=True)
    join_code: str = Field(default_factory=new_join_code, unique=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
