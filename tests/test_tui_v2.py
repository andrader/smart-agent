import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch, mock_open
from src.oas.ui.tui import TUIHandler
from src.oas.events import Event, EventManager

@pytest.fixture
def mock_client():
    return MagicMock()

@pytest.fixture
def mock_session():
    session = MagicMock()
    session.session_id = "test-session"
    session.send = AsyncMock()
    session.capabilities = {}
    session.model = "gpt-4.1"
    return session

@pytest.fixture
async def event_manager():
    em = EventManager()
    task = asyncio.create_task(em.start())
    yield em
    await em.stop()
    await task

@pytest.fixture
async def tui_handler(mock_client, mock_session, event_manager):
    with patch("src.oas.ui.tui.TUILogHandler") as mock_log_handler_cls, \
         patch("src.oas.ui.tui.Console") as mock_console_cls, \
         patch("src.oas.ui.tui.PromptSession") as mock_prompt_session_cls:
        
        # Configure mock log handler
        mock_log_handler = mock_log_handler_cls.return_value
        mock_log_handler.enabled = False
        
        handler = TUIHandler(mock_client, mock_session, event_manager)
        return handler

@pytest.mark.asyncio
async def test_tui_exit_command(tui_handler):
    tui_handler.session_prompt.prompt_async = AsyncMock(side_effect=["/exit"])
    await tui_handler.run()
    assert tui_handler._should_stop is True

@pytest.mark.asyncio
async def test_tui_debug_command(tui_handler):
    tui_handler.session_prompt.prompt_async = AsyncMock(side_effect=["/debug", "/exit"])
    
    tui_handler.log_handler.enabled = False
    await tui_handler.run()
    assert tui_handler.log_handler.enabled is True

@pytest.mark.asyncio
async def test_tui_clear_command(tui_handler):
    tui_handler.session_prompt.prompt_async = AsyncMock(side_effect=["/clear", "/exit"])
    
    await tui_handler.run()
    tui_handler.console.clear.assert_called_once()

@pytest.mark.asyncio
async def test_tui_file_resolution(tui_handler, event_manager):
    tui_handler.session_prompt.prompt_async = AsyncMock(side_effect=["Check @test.txt", "/exit"])
    
    # Mock file reading
    file_content = "Hello from test.txt"
    with patch("builtins.open", mock_open(read_data=file_content)), \
         patch("os.path.exists", return_value=True), \
         patch("os.path.isfile", return_value=True):
        
        # Capture published events
        published_events = []
        original_publish = event_manager.publish
        async def mock_publish(event):
            published_events.append(event)
            await original_publish(event)
        
        with patch.object(event_manager, "publish", side_effect=mock_publish):
            await tui_handler.run()
    
    # Check if user.message event has the file content
    user_message_events = [e for e in published_events if e.type == "user.message"]
    assert len(user_message_events) > 0
    content = user_message_events[0].data["content"]
    assert "@test.txt" in content
    assert f"\n\n--- File: test.txt ---\n{file_content}\n---" in content

@pytest.mark.asyncio
async def test_tui_status_bar_updates(tui_handler, event_manager):
    # Subscribe and wait for event to be processed
    await event_manager.publish(Event(
        type="subagent.started",
        source="system",
        session_id="test-session",
        data={"agent_name": "researcher"}
    ))
    
    # Wait a bit for EventManager to dispatch
    await asyncio.sleep(0.1)
    
    assert "researcher" in tui_handler._active_agents
    
    await event_manager.publish(Event(
        type="subagent.completed",
        source="system",
        session_id="test-session",
        data={"agent_name": "researcher"}
    ))
    
    await asyncio.sleep(0.1)
    
    assert "researcher" not in tui_handler._active_agents
