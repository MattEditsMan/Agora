"""A message in a Flusso, possibly a reply inside a thread (Filo)."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraMessage(SQLModel, table=True):
    __tablename__ = "agora_message"

    id: str = Field(default_factory=new_id, primary_key=True)
    channel_id: str = Field(index=True)
    author_id: str = Field(index=True)
    body: str
    thread_root_id: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    edited_at: datetime | None = None
    deleted: bool = Field(default=False)
