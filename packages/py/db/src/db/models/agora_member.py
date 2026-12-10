"""Membership of a person in an Orbita, with an Agora role.

Roles: ``owner`` founded the Orbita, ``mod`` keeps it healty, ``member`` takes part.
``banned`` marks an expelled person who cannot rejoin with the join code.
"""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from db.models.agora_user import new_id


class AgoraMember(SQLModel, table=True):
    __tablename__ = "agora_member"

    id: str = Field(default_factory=new_id, primary_key=True)
    space_id: str = Field(index=True)
    user_id: str = Field(index=True)
    role: str = Field(default="member")
    banned: bool = Field(default=False)
    joined_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
