import logging
import pytest
from unittest.mock import MagicMock
from rich.console import Console
from src.oas.ui.logger import TUILogHandler


@pytest.fixture
def mock_console():
    return MagicMock(spec=Console)


def test_tui_log_handler_initialization(mock_console):
    handler = TUILogHandler(mock_console)
    assert handler.console == mock_console
    assert handler.enabled is False


def test_tui_log_handler_disabled_by_default(mock_console):
    handler = TUILogHandler(mock_console)
    logger = logging.getLogger("test_disabled")
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    logger.debug("This should not be printed")
    mock_console.print.assert_not_called()


def test_tui_log_handler_enabled_prints_to_console(mock_console):
    handler = TUILogHandler(mock_console)
    handler.enabled = True
    # Add a formatter to make sure format() is called correctly
    formatter = logging.Formatter("%(message)s")
    handler.setFormatter(formatter)

    logger = logging.getLogger("test_enabled")
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    logger.debug("This should be printed")

    # Check if console.print was called
    mock_console.print.assert_called_once()
    # The argument should be a rich Text object with the correct message
    args, _ = mock_console.print.call_args
    printed_text = args[0]
    assert printed_text.plain == "This should be printed"
    assert printed_text.style == "dim grey"


def test_tui_log_handler_emit_error_handling(mock_console):
    handler = TUILogHandler(mock_console)
    handler.enabled = True

    # Mock format to raise an exception
    handler.format = MagicMock(side_effect=Exception("Formatting error"))
    # Mock handleError to verify it's called
    handler.handleError = MagicMock()

    record = logging.LogRecord(
        name="test",
        level=logging.DEBUG,
        pathname="test.py",
        lineno=10,
        msg="test message",
        args=(),
        exc_info=None,
    )

    handler.emit(record)

    handler.handleError.assert_called_once_with(record)
    mock_console.print.assert_not_called()
