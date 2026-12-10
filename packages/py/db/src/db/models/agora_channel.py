"""A Flusso inside an Orbita: a text stream or a Tavola (voice table)."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraChannel(SQLModel, table=True):
    __tablename__ = "agora_channel"

    id: str = Field(default_factory=new_id, primary_key=True)
    space_id: str = Field(index=True)
    name: str
    kind: str = Field(default="text")
    topic: str = ""
    slowmode: int = Field(default=0)
    position: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
