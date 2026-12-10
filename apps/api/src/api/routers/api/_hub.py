"""The live hub: every open WebSocket, channel subscriptions, presence and voice state.

One process holds all live connections. Serialised payloads are plain dicts so the frontend
protocol lives in one place.
"""

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket
from pydantic import BaseModel

from db.models.agora_user import AgoraUser


@dataclass
class Connection:
    user_id: str
    username: str
    display_name: str
    accent: str
    websocket: WebSocket
    channels: set[str] = field(default_factory=set)
    spaces: set[str] = field(default_factory=set)
    voice_channel: str | None = None


class Hub:
    def __init__(self) -> None:
        self._connections: dict[str, set[Connection]] = {}

    def connect(self, user: AgoraUser, websocket: WebSocket) -> Connection:
        connection = Connection(
            user_id=user.id,
            username=user.username,
            display_name=user.display_name,
            accent=user.accent,
            websocket=websocket,
        )
        self._connections.setdefault(user.id, set()).add(connection)
        return connection

    def disconnect(self, connection: Connection) -> set[str]:
        connections = self._connections.get(connection.user_id, set())
        connections.discard(connection)
        if not connections:
            self._connections.pop(connection.user_id, None)
        touched = set(connection.channels) | set(connection.spaces)
        if connection.voice_channel:
            touched.add(f"voice:{connection.voice_channel}")
        return touched

    def connections_of(self, user_id: str) -> list[Connection]:
        return list(self._connections.get(user_id, set()))

    def online_ids(self) -> list[str]:
        return list(self._connections)

    async def send_to_user(self, user_id: str, payload: dict[str, Any]) -> None:
        for connection in self.connections_of(user_id):
            await _send(connection, payload)

    async def broadcast(self, connections: set[Connection] | list[Connection], payload: dict[str, Any]) -> None:
        for connection in list(connections):
            await _send(connection, payload)


HUB = Hub()


def serialize_user(user: AgoraUser) -> dict[str, Any]:
    return {"id": user.id, "username": user.username, "display_name": user.display_name, "accent": user.accent}


async def _send(connection: Connection, payload: dict[str, Any]) -> None:
    try:
        await connection.websocket.send_text(json.dumps(payload, default=_json_default))
    except Exception:
        pass


def _json_default(value: Any) -> str:
    if isinstance(value, BaseModel):
        return value.model_dump_json()
    return str(value)


def channel_subscribers(channel_id: str) -> list[Connection]:
    return [
        connection
        for connections in HUB._connections.values()
        for connection in connections
        if channel_id in connection.channels
    ]


def space_subscribers(space_id: str) -> list[Connection]:
    return [
        connection
        for connections in HUB._connections.values()
        for connection in connections
        if space_id in connection.spaces
    ]


def voice_participants(channel_id: str) -> list[Connection]:
    return [
        connection
        for connections in HUB._connections.values()
        for connection in connections
        if connection.voice_channel == channel_id
    ]


async def notify_channel(channel_id: str, payload: dict[str, Any]) -> None:
    await broadcast(channel_subscribers(channel_id), payload)


async def notify_space(space_id: str, payload: dict[str, Any]) -> None:
    await broadcast(space_subscribers(space_id), payload)


async def run_reminder_dispatch() -> None:
    """Push due reminders to connected people every few seconds."""
    from datetime import UTC, datetime

    from db.accessors import agora_reminder as reminders_accessor
    from db.engine import get_session_maker

    while True:
        try:
            async with get_session_maker().begin() as session:
                due = await reminders_accessor.due(session, datetime.now(UTC))
                for reminder in due:
                    reminder.delivered = True
                    session.add(reminder)
                    payload = {
                        "type": "reminder",
                        "reminder": {
                            "id": reminder.id,
                            "body": reminder.body,
                            "channel_id": reminder.channel_id,
                            "message_id": reminder.message_id,
                            "due_at": reminder.due_at.isoformat(),
                        },
                    }
                    await HUB.send_to_user(reminder.user_id, payload)
        except Exception:
            pass
        await asyncio.sleep(10)
