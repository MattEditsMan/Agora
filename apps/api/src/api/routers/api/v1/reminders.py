"""Promemoria: Agora nudges you when it is time."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from api.routers.api._deps import CurrentUser, DbSession
from api.routers.api._views import ReminderView
from db.accessors import agora_reminder as reminders_accessor
from db.models.agora_reminder import AgoraReminder

router = APIRouter()


class ReminderCreate(BaseModel):
    body: str = Field(min_length=1, max_length=300)
    due_at: datetime
    channel_id: str | None = None
    message_id: str | None = None


def _view(reminder: AgoraReminder) -> ReminderView:
    return ReminderView(
        id=reminder.id,
        body=reminder.body,
        due_at=reminder.due_at.isoformat(),
        channel_id=reminder.channel_id,
        message_id=reminder.message_id,
        delivered=reminder.delivered,
        created_at=reminder.created_at.isoformat(),
    )


@router.get("", operation_id="reminders_list", summary="My Promemoria")
async def list_reminders(user: CurrentUser, session: DbSession) -> list[ReminderView]:
    rows = await reminders_accessor.for_user(session, user.id)
    return [_view(reminder) for reminder in rows]


@router.post("", operation_id="reminders_add", summary="Set a reminder")
async def add_reminder(payload: ReminderCreate, user: CurrentUser, session: DbSession) -> ReminderView:
    if payload.due_at.tzinfo is None:
        payload.due_at = payload.due_at.replace(tzinfo=UTC)
    if payload.due_at < datetime.now(UTC):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Il promemoria è nel passato")
    reminder = AgoraReminder(
        user_id=user.id,
        body=payload.body,
        due_at=payload.due_at,
        channel_id=payload.channel_id,
        message_id=payload.message_id,
    )
    reminder = await reminders_accessor.add(session, reminder)
    return _view(reminder)


@router.delete("/{reminder_id}", operation_id="reminders_remove", summary="Cancel a reminder")
async def remove_reminder(reminder_id: str, user: CurrentUser, session: DbSession) -> dict[str, bool]:
    reminder = await session.get(AgoraReminder, reminder_id)
    if reminder is None or reminder.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Promemoria inesistente")
    await reminders_accessor.drop(session, reminder)
    return {"ok": True}
