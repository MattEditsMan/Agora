"""Messages of a Flusso: reading pages and speaking."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import channel_of, member_of
from api.routers.api._hub import notify_channel
from api.routers.api._views import MessageView, UserView
from db.accessors import agora_message as messages_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_message import AgoraMessage

router = APIRouter()


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)
    thread_root_id: str | None = None


def _user_view(row) -> UserView:
    return UserView(id=row.id, username=row.username, display_name=row.display_name, accent=row.accent)


def _view(message: AgoraMessage, author, replies: int = 0) -> MessageView:
    return MessageView(
        id=message.id,
        channel_id=message.channel_id,
        author=_user_view(author) if author else None,
        body=message.body,
        thread_root_id=message.thread_root_id,
        replies=replies,
        created_at=message.created_at.isoformat(),
        edited_at=message.edited_at.isoformat() if message.edited_at else None,
        deleted=message.deleted,
    )


async def _page_views(session, channel_id: str, page: list[AgoraMessage]) -> list[MessageView]:
    counts = await messages_accessor.reply_counts(session, channel_id)
    people = await users_accessor.get_many(session, [message.author_id for message in page])
    return [_view(message, people.get(message.author_id), counts.get(message.id, 0)) for message in reversed(page)]


@router.get("", operation_id="messages_list", summary="Read a Flusso")
async def list_messages(
    channel_id: str,
    user: CurrentUser,
    session: DbSession,
    before: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[MessageView]:
    channel = await channel_of(session, channel_id)
    await member_of(session, channel.space_id, user)
    page = await messages_accessor.page(session, channel_id, before, limit)
    return await _page_views(session, channel_id, page)


@router.post("", operation_id="messages_send", summary="Speak in a Flusso")
async def send_message(channel_id: str, payload: MessageCreate, user: CurrentUser, session: DbSession) -> MessageView:
    channel = await channel_of(session, channel_id)
    await member_of(session, channel.space_id, user)

    thread_root_id = payload.thread_root_id
    if thread_root_id:
        root = await messages_accessor.get(session, thread_root_id)
        if root is None or root.channel_id != channel_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Messaggio inesistente")
        thread_root_id = root.thread_root_id or root.id

    if channel.slowmode and not thread_root_id:
        last = await messages_accessor.last_at(session, channel_id, user.id)
        if last is not None:
            elapsed = (datetime.now(last.tzinfo) - last).total_seconds()
            if elapsed < channel.slowmode:
                raise HTTPException(
                    status.HTTP_429_TOO_MANY_REQUESTS,
                    f"Rallentamento attivo: aspetta {int(channel.slowmode - elapsed)} secondi",
                )

    message = AgoraMessage(
        channel_id=channel_id,
        author_id=user.id,
        body=payload.body,
        thread_root_id=thread_root_id,
    )
    message = await messages_accessor.add(session, message)
    if thread_root_id:
        root = await messages_accessor.get(session, thread_root_id)
        if root is not None:
            counts = await messages_accessor.reply_counts(session, channel_id)
            people = await users_accessor.get_many(session, [root.author_id, user.id])
            root_view = _view(root, people.get(root.author_id), counts.get(root.id, 0))
            await notify_channel(
                channel_id,
                {"type": "thread_updated", "message": root_view.model_dump(), "reply": _view(message, user).model_dump()},
            )
    else:
        await notify_channel(channel_id, {"type": "message", "message": _view(message, user).model_dump()})
    return _view(message, user)
