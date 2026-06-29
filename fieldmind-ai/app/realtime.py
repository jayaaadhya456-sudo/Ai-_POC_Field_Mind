"""Real-time fan-out (06-API §7). In-process pub/sub standing in for Redis Streams in the POC.

Channels: `dispatch:board`, `track:{woId}`, `tech:{techId}`, `alerts:sla`.
The web dashboard subscribes over a single WebSocket and filters by channel client-side.
"""
from __future__ import annotations

import asyncio
import json
from collections import deque
from datetime import datetime, timezone


class EventHub:
    def __init__(self, history: int = 200) -> None:
        self._subscribers: set[asyncio.Queue] = set()
        self._recent: deque[dict] = deque(maxlen=history)

    async def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.add(q)
        # replay recent so a fresh client paints immediately
        for evt in list(self._recent):
            await q.put(evt)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    def publish(self, channel: str, event_type: str, data: dict) -> None:
        evt = {
            "channel": channel,
            "type": event_type,
            "time": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        self._recent.append(evt)
        for q in list(self._subscribers):
            try:
                q.put_nowait(evt)
            except asyncio.QueueFull:  # pragma: no cover
                pass

    @staticmethod
    def serialize(evt: dict) -> str:
        return json.dumps(evt, default=str)


hub = EventHub()
