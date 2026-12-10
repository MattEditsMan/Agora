"""Edit or retract one of your messages; moderators can retract anyone's."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import channel_of, member_of, message_space_id, mod_of
from api.routers.api._hub import notify_channel
from api.routers.api._views import MessageView, OkResult, UserView
from db.accessors import agora_message as messages_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_message import AgoraMessage

router = APIRouter()


class MessageUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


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


async def _with_author(session, message: AgoraMessage) -> MessageView:
    people = await users_accessor.get_many(session, [message.author_id])
    return _view(message, people.get(message.author_id))


@router.patch("", operation_id="messages_edit", summary="Edit a message")
async def edit_message(message_id: str, payload: MessageUpdate, user: CurrentUser, session: DbSession) -> MessageView:
    message = await messages_accessor.get(session, message_id)
    if message is None or message.deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Messaggio inesistente")
    if message.author_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Puoi modificare solo i tuoi messaggi")
    message.body = payload.body
    message.edited_at = datetime.now(UTC)
    message = await messages_accessor.save(session, message)
    view = await _with_author(session, message)
    await notify_channel(message.channel_id, {"type": "message_updated", "message": view.model_dump()})
    return view


@router.delete("", operation_id="messages_delete", summary="Retract a message")
async def delete_message(message_id: str, user: CurrentUser, session: DbSession) -> OkResult:
    message = await messages_accessor.get(session, message_id)
    if message is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Messaggio inesistente")
    if message.author_id != user.id:
        space_id = await message_space_id(session, message)
        await mod_of(session, space_id, user)
    message.deleted = True
    message.body = ""
    message = await messages_accessor.save(session, message)
    await notify_channel(message.channel_id, {"type": "message_deleted", "message_id": message.id})
    return OkResult()


@router.get("/thread", operation_id="messages_thread", summary="Read a Filo")
async def read_thread(message_id: str, user: CurrentUser, session: DbSession) -> list[MessageView]:
    message = await messages_accessor.get(session, message_id)
    if message is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Messaggio inesistente")
    channel = await channel_of(session, message.channel_id)
    await member_of(session, channel.space_id, user)
    root_id = message.thread_root_id or message.id
    root = await messages_accessor.get(session, root_id) or message
    replies = await messages_accessor.thread(session, root_id)
    people = await users_accessor.get_many(session, [root.author_id] + [reply.author_id for reply in replies])
    counts = await messages_accessor.reply_counts(session, message.channel_id)
    return [
        _view(root, people.get(root.author_id), counts.get(root.id, 0)),
        *[_view(reply, people.get(reply.author_id)) for reply in replies],
    ]
