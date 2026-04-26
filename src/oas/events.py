import asyncio
import inspect
from typing import Any, Callable, Dict, List, Union, Coroutine, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class Event(BaseModel):
    type: str
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str = "system"
    session_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)


class EventManager:
    def __init__(self):
        self._queue: asyncio.Queue[Event] = asyncio.Queue()
        self._subscribers: Dict[str, List[Callable]] = {}
        self._running = False
        self._loop_task: Optional[asyncio.Task] = None

    def subscribe(
        self,
        event_type: str,
        callback: Callable[[Event], Union[None, Coroutine[Any, Any, None]]],
    ):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        logger.debug(f"Subscribed to {event_type}")

    async def publish(self, event: Event):
        await self._queue.put(event)
        logger.debug(f"Published event: {event.type}")

    async def _dispatch(self, event: Event):
        subscribers = self._subscribers.get(event.type, [])
        # Also support wildcard or general subscribers if needed, but keeping it simple for now

        tasks = []
        for callback in subscribers:
            if inspect.iscoroutinefunction(callback):
                tasks.append(callback(event))
            else:
                # Run sync callback in a thread or just call it if it's fast
                # For now, just call it.
                try:
                    callback(event)
                except Exception as e:
                    logger.error(f"Error in sync callback for {event.type}: {e}")

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def start(self):
        self._running = True
        logger.info("EventManager started")
        while self._running:
            try:
                # Use wait_for to allow checking self._running periodically if queue is empty
                # or just get() if we rely on stop() to put a sentinel
                event = await self._queue.get()
                if event is None:  # Sentinel
                    self._queue.task_done()
                    break

                await self._dispatch(event)
                self._queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in event loop: {e}")

        self._running = False
        logger.info("EventManager stopped")

    async def stop(self):
        self._running = False
        await self._queue.put(None)  # Sentinel to wake up the loop
        logger.info("EventManager stop signaled")
