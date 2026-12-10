"""The live socket: channels subscriptions, presence, typing, voice tables and reminders."""

import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.routers.api._deps import websocket_user
from api.routers.api._hub import (
    HUB,
    Connection,
    voice_participants,
)
from db.accessors import agora_channel as channels_accessor
from db.accessors import agora_member as members_accessor
from db.engine import get_session_maker

router = APIRouter()

_reminder_task: asyncio.Task | None = None


def _start_reminders() -> None:
    global _reminder_task
    if _reminder_task is None or _reminder_task.done():
        from api.routers.api._hub import run_reminder_dispatch

        _reminder_task = asyncio.create_task(run_reminder_dispatch())


def _voice_roster(channel_id: str) -> list[dict]:
    return [
        {
            "user_id": connection.user_id,
            "username": connection.username,
            "display_name": connection.display_name,
            "accent": connection.accent,
            "muted": False,
        }
        for connection in voice_participants(channel_id)
    ]


async def _broadcast_voice(channel_id: str, action: str, extra: dict | None = None) -> None:
    from api.routers.api._hub import notify_channel

    payload = {"type": "voice", "action": action, "channel_id": channel_id, "participants": _voice_roster(channel_id)}
    if extra:
        payload.update(extra)
    await notify_channel(channel_id, payload)


async def _handle(connection: Connection, data: dict, websocket: WebSocket) -> None:
    kind = data.get("type")

    if kind == "join_channel":
        channel_id = str(data.get("channel_id", ""))
        async with get_session_maker().begin() as session:
            channel = await channels_accessor.get(session, channel_id)
            if channel is None:
                return
            member = await members_accessor.get(session, channel.space_id, connection.user_id)
            if member is None or member.banned:
                return
        connection.channels.add(channel_id)
        await websocket.send_json({"type": "joined_channel", "channel_id": channel_id})

    elif kind == "leave_channel":
        connection.channels.discard(str(data.get("channel_id", "")))

    elif kind == "presence":
        space_id = str(data.get("space_id", ""))
        async with get_session_maker().begin() as session:
            member = await members_accessor.get(session, space_id, connection.user_id)
            if member is None or member.banned:
                return
        connection.spaces.add(space_id)
        from api.routers.api._hub import notify_space

        online = sorted({c.user_id for c in _space_connections(space_id)})
        await notify_space(space_id, {"type": "presence", "space_id": space_id, "online": online})

    elif kind == "typing":
        from api.routers.api._hub import notify_channel

        channel_id = str(data.get("channel_id", ""))
        if channel_id in connection.channels:
            await notify_channel(
                channel_id,
                {
                    "type": "typing",
                    "channel_id": channel_id,
                    "user_id": connection.user_id,
                    "display_name": connection.display_name,
                },
            )

    elif kind == "voice_join":
        channel_id = str(data.get("channel_id", ""))
        connection.voice_channel = channel_id
        connection.channels.add(channel_id)
        await _broadcast_voice(channel_id, "roster")

    elif kind == "voice_leave":
        channel_id = connection.voice_channel
        if channel_id:
            connection.voice_channel = None
            await _broadcast_voice(channel_id, "roster")

    elif kind == "voice_signal":
        target = str(data.get("to", ""))
        await HUB.send_to_user(
            target,
            {
                "type": "voice",
                "action": "signal",
                "from": connection.user_id,
                "channel_id": data.get("channel_id"),
                "data": data.get("data", {}),
            },
        )


def _space_connections(space_id: str) -> list[Connection]:
    from api.routers.api._hub import space_subscribers

    return space_subscribers(space_id)


@router.websocket("/ws")
async def live_socket(websocket: WebSocket) -> None:
    _start_reminders()
    async with get_session_maker().begin() as session:
        user = await websocket_user(websocket, session)
    if user is None:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    connection = HUB.connect(user, websocket)
    await websocket.send_json(
        {
            "type": "ready",
            "user": {
                "id": user.id,
                "username": user.username,
                "display_name": user.display_name,
                "accent": user.accent,
            },
            "server_time": datetime.now(UTC).isoformat(),
        }
    )
    try:
        while True:
            data = await websocket.receive_json()
            if isinstance(data, dict):
                await _handle(connection, data, websocket)
    except WebSocketDisconnect:
        pass
    finally:
        voice_channel = connection.voice_channel
        HUB.disconnect(connection)
        if voice_channel:
            await _broadcast_voice(voice_channel, "roster")
        for space_id in list(connection.spaces):
            from api.routers.api._hub import notify_space

            online = sorted({c.user_id for c in _space_connections(space_id)})
            await notify_space(space_id, {"type": "presence", "space_id": space_id, "online": online})
