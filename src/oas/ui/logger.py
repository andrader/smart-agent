import logging
from rich.console import Console
from rich.text import Text


class TUILogHandler(logging.Handler):
    """
    A logging handler that outputs to a Rich console when enabled.
    This is used to display debug logs in the terminal during development
    or when 'debug mode' is toggled.
    """

    def __init__(self, console: Console):
        super().__init__()
        self.console = console
        self.enabled = False

    def emit(self, record: logging.LogRecord):
        """
        Intercepts a log record and prints it to the rich console
        if the handler is enabled.
        """
        if not self.enabled:
            return

        try:
            # We try to format the record using the handler's formatter if available
            msg = self.format(record)
            # Apply a dimmed grey style for debug logs in the TUI
            text = Text(msg, style="dim grey")
            self.console.print(text)
        except Exception:
            # logging.Handler.handleError is the standard way to handle
            # errors during logging emit
            self.handleError(record)
