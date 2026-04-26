import pytest
import asyncio
from typing import Any, Dict
from src.oas.events import EventManager, Event

class SampleEvent(Event):
    type: str = "test.event"
    payload: Dict[str, Any]

@pytest.mark.asyncio
async def test_event_manager_dispatches_event():
    manager = EventManager()
    received_events = []

    async def subscriber(event: Event):
        received_events.append(event)

    manager.subscribe("test.event", subscriber)
    
    # Start the event loop
    loop_task = asyncio.create_task(manager.start())
    
    # Publish an event
    event = SampleEvent(payload={"data": "hello"})
    await manager.publish(event)
    
    # Give some time for dispatch
    await asyncio.sleep(0.1)
    
    assert len(received_events) == 1
    assert received_events[0].type == "test.event"
    assert received_events[0].payload["data"] == "hello"
    
    # Cleanup
    await manager.stop()
    await loop_task

@pytest.mark.asyncio
async def test_event_manager_multiple_subscribers():
    manager = EventManager()
    count = 0

    async def sub1(event: Event):
        nonlocal count
        count += 1

    async def sub2(event: Event):
        nonlocal count
        count += 1

    manager.subscribe("test.event", sub1)
    manager.subscribe("test.event", sub2)
    
    loop_task = asyncio.create_task(manager.start())
    await manager.publish(SampleEvent(payload={}))
    await asyncio.sleep(0.1)
    
    assert count == 2
    
    await manager.stop()
    await loop_task

@pytest.mark.asyncio
async def test_event_manager_different_types():
    manager = EventManager()
    events_a = []
    events_b = []

    manager.subscribe("type.a", lambda e: events_a.append(e))
    manager.subscribe("type.b", lambda e: events_b.append(e))
    
    loop_task = asyncio.create_task(manager.start())
    
    class EventA(Event):
        type: str = "type.a"

    class EventB(Event):
        type: str = "type.b"
    
    await manager.publish(EventA())
    await manager.publish(EventB())
    await asyncio.sleep(0.1)
    
    assert len(events_a) == 1
    assert len(events_b) == 1
    
    await manager.stop()
    await loop_task
