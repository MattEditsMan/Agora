"""Segnalibri: messages you keep at hand."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._guards import channel_of, member_of
from api.routers.api._views import BookmarkSaved, BookmarkView, MessageView, UserView
from db.accessors import agora_bookmark as bookmarks_accessor
from db.accessors import agora_message as messages_accessor
from db.accessors import agora_user as users_accessor
from db.models.agora_bookmark import AgoraBookmark

router = APIRouter()


class BookmarkCreate(BaseModel):
    message_id: str


def _user_view(row) -> UserView:
    return UserView(id=row.id, username=row.username, display_name=row.display_name, accent=row.accent)


@router.get("", operation_id="bookmarks_list", summary="My Segnalibri")
async def list_bookmarks(user: CurrentUser, session: DbSession) -> list[BookmarkView]:
    rows = await bookmarks_accessor.for_user(session, user.id)
    messages = [await messages_accessor.get(session, row.message_id) for row in rows]
    live = [message for message in messages if message is not None and not message.deleted]
    people = await users_accessor.get_many(session, [message.author_id for message in live])
    result = []
    for row, message in zip(rows, messages):
        if message is None or message.deleted:
            continue
        result.append(
            BookmarkView(
                bookmark_id=row.id,
                saved_at=row.created_at.isoformat(),
                message=MessageView(
                    id=message.id,
                    channel_id=message.channel_id,
                    author=_user_view(people[message.author_id]) if message.author_id in people else None,
                    body=message.body,
                    thread_root_id=message.thread_root_id,
                    created_at=message.created_at.isoformat(),
                    edited_at=message.edited_at.isoformat() if message.edited_at else None,
                    deleted=message.deleted,
                ),
            )
        )
    return result


@router.post("", operation_id="bookmarks_add", summary="Keep a message")
async def add_bookmark(payload: BookmarkCreate, user: CurrentUser, session: DbSession) -> BookmarkSaved:
    message = await messages_accessor.get(session, payload.message_id)
    if message is None or message.deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Messaggio inesistente")
    channel = await channel_of(session, message.channel_id)
    await member_of(session, channel.space_id, user)
    existing = await bookmarks_accessor.get(session, user.id, message.id)
    if existing is not None:
        return BookmarkSaved(bookmark_id=existing.id)
    row = await bookmarks_accessor.add(session, AgoraBookmark(user_id=user.id, message_id=message.id))
    return BookmarkSaved(bookmark_id=row.id)


@router.delete("/{message_id}", operation_id="bookmarks_remove", summary="Drop a message from your Segnalibri")
async def remove_bookmark(message_id: str, user: CurrentUser, session: DbSession) -> dict[str, bool]:
    row = await bookmarks_accessor.get(session, user.id, message_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segnalibro inesistente")
    await bookmarks_accessor.drop(session, row)
    return {"ok": True}
