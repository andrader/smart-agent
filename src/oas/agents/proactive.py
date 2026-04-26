import asyncio
import logging
from datetime import datetime
from src.oas.events import EventManager, Event

logger = logging.getLogger(__name__)


class ProactiveEvent(Event):
    type: str = "proactive.event"
    source: str = "proactive_assistant"


class ProactiveAssistant:
    def __init__(self, event_manager: EventManager, interval: float = 60.0):
        self.event_manager = event_manager
        self.interval = interval
        self._running = False
        self._task: asyncio.Task | None = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"ProactiveAssistant started with interval {self.interval}s")

    async def _run_loop(self):
        while self._running:
            try:
                event = ProactiveEvent(
                    data={
                        "message": "Periodic proactive check",
                        "time": datetime.now().isoformat(),
                    }
                )
                await self.event_manager.publish(event)
                await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in ProactiveAssistant loop: {e}")
                await asyncio.sleep(1)  # Wait a bit before retrying

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("ProactiveAssistant stopped")
