"""A reminder: Agora nudges a person at ``due_at``."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraReminder(SQLModel, table=True):
    __tablename__ = "agora_reminder"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(index=True)
    body: str
    channel_id: str | None = None
    message_id: str | None = None
    due_at: datetime = Field(index=True)
    delivered: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
