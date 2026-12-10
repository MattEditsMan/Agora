"""A bookmark: a message a person pinned for themselves."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraBookmark(SQLModel, table=True):
    __tablename__ = "agora_bookmark"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(index=True)
    message_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
