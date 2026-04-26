import logging
from datetime import datetime
from rich.panel import Panel
from rich.text import Text
from rich.console import RenderableType

class TUIFormatter:
    """Handles visual formatting of messages and logs for the TUI."""

    def format_message(self, role: str, content: str) -> RenderableType:
        """
        Formats a message based on the role.
        
        Assistant messages are returned as a Rich Panel with green text and blue border.
        User messages are returned as a bold cyan formatted string.
        """
        if role == "assistant":
            return Panel(
                Text(content, style="green"),
                border_style="blue",
                expand=False
            )
        elif role == "user":
            return f"[bold cyan]You:[/bold cyan] {content}"
        
        return f"{role}: {content}"

    def format_log(self, record: logging.LogRecord) -> str:
        """
        Formats a log record as a dimmed string with timestamp, level, name, and message.
        """
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {record.levelname} {record.name}: {record.getMessage()}"
        return f"[dim]{log_message}[/dim]"
