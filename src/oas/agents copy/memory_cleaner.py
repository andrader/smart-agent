import logging
from src.oas.events import EventManager, Event
from src.oas.memory.manager import MemoryManager

logger = logging.getLogger(__name__)


class MemoryCleaner:
    def __init__(self, event_manager: EventManager, memory_manager: MemoryManager):
        self.event_manager = event_manager
        self.memory_manager = memory_manager
        self._running = False

    def start(self):
        if self._running:
            return
        self.event_manager.subscribe("session.ended", self.on_session_ended)
        self._running = True
        logger.info("MemoryCleaner started and subscribed to session.ended")

    def stop(self):
        if not self._running:
            return
        # Note: EventManager doesn't have unsubscribe yet,
        # but we can set _running to False to ignore events
        self._running = False
        logger.info("MemoryCleaner stopped")

    async def on_session_ended(self, event: Event):
        if not self._running:
            return
        session_id = event.session_id
        if session_id:
            logger.info(f"Session {session_id} ended. Triggering memory distillation.")
            await self.memory_manager.distill_memory(session_id)
        else:
            logger.warning("session.ended event received without session_id")
