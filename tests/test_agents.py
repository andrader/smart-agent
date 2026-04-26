import asyncio
import pytest
from src.oas.events import EventManager, Event
from src.oas.memory.manager import MemoryManager
from src.oas.agents.memory_cleaner import MemoryCleaner
from src.oas.agents.proactive import ProactiveAssistant, ProactiveEvent


@pytest.mark.asyncio
async def test_memory_cleaner_distills_on_session_ended():
    event_manager = EventManager()
    memory_manager = MemoryManager(db_url="sqlite+aiosqlite:///:memory:")
    await memory_manager.initialize_db()

    cleaner = MemoryCleaner(event_manager, memory_manager)
    cleaner.start()

    # Mock distill_memory
    distill_called_with = []

    async def mock_distill(session_id: str):
        distill_called_with.append(session_id)

    memory_manager.distill_memory = mock_distill

    # Start event manager
    em_task = asyncio.create_task(event_manager.start())

    # Publish session.ended event
    await event_manager.publish(
        Event(type="session.ended", source="test", session_id="test-session")
    )

    # Wait a bit for processing
    await asyncio.sleep(0.1)

    assert "test-session" in distill_called_with

    cleaner.stop()
    await event_manager.stop()
    await em_task


@pytest.mark.asyncio
async def test_proactive_assistant_publishes_events():
    event_manager = EventManager()

    # Subscribe to proactive events
    events_received = []

    async def on_proactive_event(event: Event):
        events_received.append(event)

    event_manager.subscribe("proactive.event", on_proactive_event)

    assistant = ProactiveAssistant(event_manager, interval=0.1)

    # Start event manager and assistant
    em_task = asyncio.create_task(event_manager.start())
    assistant.start()

    # Wait for at least one event
    await asyncio.sleep(0.25)

    assert len(events_received) >= 1
    assert all(isinstance(e, ProactiveEvent) for e in events_received)

    await assistant.stop()
    await event_manager.stop()
    await em_task
