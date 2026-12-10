"""Response models shared by the v1 routes: one schema per kind of answer."""

from pydantic import BaseModel


class UserView(BaseModel):
    id: str
    username: str
    display_name: str
    accent: str


class MessageView(BaseModel):
    id: str
    channel_id: str
    author: UserView | None = None
    body: str
    thread_root_id: str | None = None
    replies: int = 0
    created_at: str
    edited_at: str | None = None
    deleted: bool = False


class ChannelView(BaseModel):
    id: str
    name: str
    kind: str
    topic: str
    slowmode: int
    position: int | None = None


class MemberView(BaseModel):
    user: UserView
    role: str
    banned: bool = False
    joined_at: str


class SpaceSummary(BaseModel):
    id: str
    name: str
    description: str
    join_code: str
    role: str
    owner: UserView | None = None
    created_at: str


class SpaceDetail(BaseModel):
    id: str
    name: str
    description: str
    join_code: str
    my_role: str
    channels: list[ChannelView]
    members: list[MemberView]


class SpacePatchResult(BaseModel):
    id: str
    name: str
    description: str


class JoinResult(BaseModel):
    space_id: str
    name: str


class BookmarkSaved(BaseModel):
    bookmark_id: str


class BookmarkView(BaseModel):
    bookmark_id: str
    saved_at: str
    message: MessageView


class ReminderView(BaseModel):
    id: str
    body: str
    due_at: str
    channel_id: str | None = None
    message_id: str | None = None
    delivered: bool = False
    created_at: str


class RoleResult(BaseModel):
    user_id: str
    role: str


class ExpelResult(BaseModel):
    user_id: str
    banned: bool


class OkResult(BaseModel):
    ok: bool = True
