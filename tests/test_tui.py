import pytest
from unittest.mock import AsyncMock, patch
from src.oas.ui.tui import TUIHandler
from src.oas.events import EventManager, Event


@pytest.fixture
def event_manager():
    return EventManager()


@pytest.fixture
def mock_session():
    session = AsyncMock()
    session.ui = AsyncMock()
    # Mock capabilities for UI elicitation
    session.capabilities = {"ui": {"elicitation": True}}
    # Pydantic Event expects session_id to be a string
    session.session_id = "test-session-id"
    return session


@pytest.fixture
def mock_client():
    client = AsyncMock()
    return client


@pytest.mark.asyncio
async def test_tui_handler_initialization(mock_client, mock_session, event_manager):
    handler = TUIHandler(mock_client, mock_session, event_manager)
    assert handler.client == mock_client
    assert handler.session == mock_session
    assert handler.event_manager == event_manager


@pytest.mark.asyncio
async def test_tui_handler_main_loop_user_input(
    mock_client, mock_session, event_manager
):
    # Test that TUIHandler gets input and publishes an event
    handler = TUIHandler(mock_client, mock_session, event_manager)

    # Verify event was published (we must subscribe BEFORE running the loop)
    received_events = []
    event_manager.subscribe("user.message", lambda e: received_events.append(e))

    # First call returns "hello", second call returns "exit" to stop the loop
    mock_session.ui.input.side_effect = ["hello", "exit"]

    # We need to manually process the queue because event_manager.start() isn't running
    # but handler.run() calls event_manager.publish()
    await handler.run()

    # Verify input was called twice
    assert mock_session.ui.input.call_count == 2
    mock_session.ui.input.assert_any_call("You: ")

    # Verify events were put in the queue
    assert event_manager._queue.qsize() == 1
    event = await event_manager._queue.get()

    assert event.type == "user.message"
    assert event.data["content"] == "hello"


@pytest.mark.asyncio
async def test_tui_handler_displays_assistant_message(
    mock_client, mock_session, event_manager
):
    handler = TUIHandler(mock_client, mock_session, event_manager)

    # Mock event from assistant
    class AssistantEvent(Event):
        type: str = "assistant.message"
        data: dict = {"content": "Hello from assistant"}

    # We want to verify that handler reacts to assistant.message
    # For now, let's assume it prints or updates something we can verify
    # Maybe we can mock print or a display method
    with patch("builtins.print") as mock_print:
        await handler.handle_assistant_message(AssistantEvent())
        mock_print.assert_any_call("Assistant: Hello from assistant")


@pytest.mark.asyncio
async def test_tui_handler_subagent_events(mock_client, mock_session, event_manager):
    handler = TUIHandler(mock_client, mock_session, event_manager)

    # Mock subagent event
    class SubagentEvent(Event):
        type: str = "subagent.started"
        data: dict = {"agent_name": "researcher"}

    with patch("builtins.print") as mock_print:
        await handler.handle_subagent_event(SubagentEvent())
        mock_print.assert_any_call("[researcher] started")
