import asyncio
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import select, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
logger = logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)


def seats_snapshot(session: Session) -> list[dict]:
    rows = session.execute(
        select(Event.id.label("event_id"), FREE_SEATS.label("free_seats"), Event.status, Event.capacity)
        .where(Event.status == "published")
    ).mappings()
    return [dict(row) for row in rows]


class ViewerHub:
    """Для каждой вкладки достаточно последнего значения счётчика."""

    def __init__(self) -> None:
        self.rooms: dict[int, set[asyncio.Queue[int]]] = {}

    def subscribe(self, event_id: int) -> asyncio.Queue[int]:
        queue = asyncio.Queue[int](maxsize=1)
        room = self.rooms.setdefault(event_id, set())
        room.add(queue)
        self.broadcast(room)
        return queue

    def unsubscribe(self, event_id: int, queue: asyncio.Queue[int]) -> None:
        room = self.rooms[event_id]
        room.discard(queue)
        if room:
            self.broadcast(room)
        else:
            del self.rooms[event_id]

    @staticmethod
    def broadcast(room: set[asyncio.Queue[int]]) -> None:
        for queue in room:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(len(room))


viewers = ViewerHub()


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:

    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        """Одно соединение LISTEN на весь процесс. Оборвалось — через 2 секунды заново."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notify in conn.notifies():
                        self.publish(notify.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                # Завершаем потоки, чтобы после разрыва клиенты получили свежий снимок.
                for subscription in self._subscriptions:
                    subscription.dropped = True
                    if subscription.queue.empty():
                        subscription.queue.put_nowait("")
                self._subscriptions.clear()
                await asyncio.sleep(2)

hub = SeatsHub()