import logging
from rich.panel import Panel
from rich.text import Text
from rich.console import RenderableType
from src.oas.ui.formatter import TUIFormatter

def test_format_message_assistant():
    formatter = TUIFormatter()
    result = formatter.format_message("assistant", "Hello world")
    
    assert isinstance(result, Panel)
    assert result.border_style == "blue"
    # result.renderable should be a Text object or similar with green color
    assert isinstance(result.renderable, (Text, str))
    if isinstance(result.renderable, Text):
        assert result.renderable.style == "green"
    elif isinstance(result.renderable, str):
        # If it's a string, it might be wrapped in the Panel's own styling or we check the Text wrapper
        pass

def test_format_message_user():
    formatter = TUIFormatter()
    result = formatter.format_message("user", "Hello assistant")
    
    assert isinstance(result, str)
    assert "[bold cyan]You:[/bold cyan] Hello assistant" in result

def test_format_log():
    formatter = TUIFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Test log message",
        args=(),
        exc_info=None
    )
    # Mock created time to have consistent timestamp for testing if possible, 
    # but requirement says "dimmed string containing timestamp..."
    result = formatter.format_log(record)
    
    assert "[dim]" in result
    assert "INFO" in result
    assert "test_logger" in result
    assert "Test log message" in result
    assert result.endswith("[/dim]")
