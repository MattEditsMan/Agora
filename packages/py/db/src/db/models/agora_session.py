"""A login session: an opaque cookie token."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraSession(SQLModel, table=True):
    __tablename__ = "agora_session"

    token: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
