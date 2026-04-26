import asyncio
import logging
import os
import re
from io import StringIO
from typing import Set, Optional, List

from prompt_toolkit import Application, ANSI
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.containers import HSplit, Window, FloatContainer, Float
from prompt_toolkit.layout.menus import CompletionsMenu
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.layout.processors import BeforeInput
from prompt_toolkit.widgets import HorizontalLine
from rich.console import Console

from copilot import CopilotClient
from copilot.session import CopilotSession
from src.oas.events import EventManager, Event
from src.oas.ui.formatter import TUIFormatter
from src.oas.ui.completer import OASCompleter
from src.oas.ui.logger import TUILogHandler

logger = logging.getLogger(__name__)


class TUIHandler:
    def __init__(
        self,
        client: CopilotClient,
        session: CopilotSession,
        event_manager: EventManager,
    ):
        self.client = client
        self.session = session
        self.event_manager = event_manager
        self._should_stop = False
        self._processing = False
        self._current_send_task: Optional[asyncio.Task] = None
        self._active_agents: Set[str] = set()
        self._tokens = 0
        self._spinner_idx = 0
        self._spin_chars = ["|", "/", "-", "\\"]
        
        # History storage
        self._history_ansi: List[str] = []
        self._history_control = FormattedTextControl(text="")
        self.input_history = InMemoryHistory()

        # UI Components
        self._render_console = Console(force_terminal=True, width=100)
        self.formatter = TUIFormatter()
        self.completer = OASCompleter()

        # Key bindings
        self.kb = KeyBindings()

        @self.kb.add("escape")
        def _(event):
            """Stop current agent task on Esc."""
            if self._processing:
                self.cancel_current_task()

        @self.kb.add("c-c")
        def _(event):
            """Handle Ctrl+C to exit."""
            self._should_stop = True
            event.app.exit()

        @self.kb.add("enter")
        def _(event):
            """Process input on Enter."""
            if not self._processing:
                text = self.input_buffer.text.strip()
                if text:
                    self.input_buffer.reset()
                    asyncio.create_task(self._handle_input(text))

        @self.kb.add("up")
        def _(event):
            """Navigate history up."""
            self.input_buffer.history_backward()

        @self.kb.add("down")
        def _(event):
            """Navigate history down."""
            self.input_buffer.history_forward()

        @self.kb.add("pageup")
        def _(event):
            """Scroll history up."""
            self.history_window.vertical_scroll = max(0, self.history_window.vertical_scroll - 5)

        @self.kb.add("pagedown")
        def _(event):
            """Scroll history down."""
            self.history_window.vertical_scroll += 5

        # Buffers
        self.input_buffer = Buffer(
            completer=self.completer, 
            history=self.input_history,
            multiline=False,
            complete_while_typing=True
        )
        
        # Layout
        self.history_window = Window(content=self._history_control, wrap_lines=True)
        self.input_window = Window(
            content=BufferControl(
                buffer=self.input_buffer,
                input_processors=[BeforeInput("You: ")]
            ),
            height=1,
        )
        
        self.status_window = Window(
            content=FormattedTextControl(text=self._get_bottom_toolbar),
            height=1,
            style="reverse",
        )

        body = HSplit([
            self.history_window,
            HorizontalLine(),
            self.input_window,
            self.status_window,
        ])

        # Add float for autocomplete menu
        self.layout = Layout(
            FloatContainer(
                content=body,
                floats=[
                    Float(
                        xcursor=True,
                        ycursor=True,
                        content=CompletionsMenu(max_height=16),
                    )
                ],
            )
        )

        # Application
        self.app = Application(
            layout=self.layout,
            key_bindings=self.kb,
            full_screen=True,
            mouse_support=False,  # Disabled to allow terminal selection/copy
        )

        # Logging integration
        self.log_handler = TUILogHandler(self._render_console)
        # Bridge log records to our history
        self.log_handler.emit = self._emit_log_to_history
        root_logger = logging.getLogger()
        root_logger.addHandler(self.log_handler)

        # Subscriptions
        self.event_manager.subscribe("assistant.message", self.handle_assistant_message)
        self.event_manager.subscribe("user.message", self.handle_user_message)
        self.event_manager.subscribe("subagent.started", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.completed", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.error", self.handle_subagent_event)
        self.event_manager.subscribe("session.updated", self.handle_session_updated)
        self.event_manager.subscribe("tool.call", self.handle_tool_call)

        self._setup_session_bridge()

    def _emit_log_to_history(self, record):
        if self.log_handler.enabled:
            formatted = self.formatter.format_log(record)
            self._add_to_history(formatted)

    def _setup_session_bridge(self):
        from copilot.generated.session_events import (
            AssistantMessageData,
            SessionIdleData,
            PermissionRequest,
        )

        def on_session_event(event):
            if isinstance(event.data, AssistantMessageData):
                asyncio.create_task(
                    self.event_manager.publish(
                        Event(
                            type="assistant.message",
                            source="assistant",
                            session_id=self.session.session_id,
                            data={"content": event.data.content},
                        )
                    )
                )
            elif isinstance(event.data, SessionIdleData):
                self._processing = False
                self.app.invalidate()
            elif isinstance(event.data, PermissionRequest):
                detail = ""
                if event.data.kind.value == "shell":
                    detail = event.data.full_command_text or ""
                elif event.data.kind.value == "write":
                    detail = event.data.file_name or ""

                asyncio.create_task(
                    self.event_manager.publish(
                        Event(
                            type="tool.call",
                            source="assistant",
                            session_id=self.session.session_id,
                            data={"kind": event.data.kind.value, "detail": detail},
                        )
                    )
                )

        self.session.on(on_session_event)

    def _render_to_ansi_string(self, renderable) -> str:
        """Convert a Rich renderable to an ANSI string."""
        with StringIO() as buf:
            console = Console(file=buf, force_terminal=True, width=self._render_console.width)
            console.print(renderable)
            return buf.getvalue()

    def _add_to_history(self, renderable):
        ansi_str = self._render_to_ansi_string(renderable)
        self._history_ansi.append(ansi_str)
        # Update the control
        self._history_control.text = ANSI("".join(self._history_ansi))
        # Ensure the layout knows we changed the control text
        self.app.invalidate()
        # Delay scrolling until after invalidation to get correct heights
        asyncio.create_task(self._scroll_to_bottom())

    async def _scroll_to_bottom(self):
        # Allow one loop for rendering to complete
        await asyncio.sleep(0.05)
        if self.history_window.render_info:
            content_height = self._history_control.preferred_height(
                self.history_window.render_info.window_width,
                None,
                False,
                None
            )
            # Default to 0 if preferred_height returned None
            content_height = content_height or 0
            self.history_window.vertical_scroll = max(0, content_height - self.history_window.render_info.window_height)
            self.app.invalidate()

    def _get_bottom_toolbar(self):
        spinner = self._spin_chars[self._spinner_idx % len(self._spin_chars)]
        model = self.session.model if hasattr(self.session, "model") else "unknown"
        cwd = os.path.basename(os.getcwd())
        status = "PROCESSING (Esc to cancel)" if self._processing else "READY"
        
        agents = (
            f" | Agents: {', '.join(self._active_agents)}"
            if self._active_agents
            else ""
        )

        return ANSI(
            f"\x1b[36;1m {spinner} \x1b[0m"
            f"[{'\x1b[31;1m' if self._processing else '\x1b[32;1m'}{status}\x1b[0m] "
            f"\x1b[32;1mModel: {model} | \x1b[0m"
            f"\x1b[33;1mContext: {self._tokens} tokens | \x1b[0m"
            f"\x1b[34;1mCWD: {cwd}\x1b[0m"
            f"\x1b[35;1m{agents}\x1b[0m"
        )

    async def _spinner_task(self):
        while not self._should_stop:
            self._spinner_idx += 1
            if self.app:
                self.app.invalidate()
            await asyncio.sleep(0.1)

    def cancel_current_task(self):
        if self._current_send_task:
            self._current_send_task.cancel()
            self._processing = False
            self._add_to_history("\x1b[31;1mTask cancelled by user.\x1b[0m")
            self.app.invalidate()

    async def _handle_input(self, user_input: str):
        if user_input.startswith("/"):
            cmd = user_input.split()[0].lower()
            if cmd == "/exit":
                self._should_stop = True
                self.app.exit()
                return
            elif cmd == "/debug":
                self.log_handler.enabled = not self.log_handler.enabled
                status = "enabled" if self.log_handler.enabled else "disabled"
                self._add_to_history(f"\x1b[90mDebug mode {status}.\x1b[0m")
                return
            elif cmd == "/clear":
                self._history_ansi = []
                self._history_control.text = ""
                self.app.invalidate()
                return
            elif cmd == "/models":
                self._add_to_history("\x1b[90mAvailable models: gpt-4.1, gpt-3.5-turbo\x1b[0m")
                return
            elif cmd == "/tasks":
                if not self._active_agents:
                    self._add_to_history("\x1b[90mNo active background agents.\x1b[0m")
                else:
                    msg = "\x1b[90mActive Agents:\x1b[0m\n"
                    for agent in self._active_agents:
                        msg += f" - \x1b[35m{agent}\x1b[0m: \x1b[32mrunning\x1b[0m\n"
                    self._add_to_history(msg)
                return

        final_content = self._resolve_file_tags(user_input)
        
        # Echo user message to history
        self._add_to_history(self.formatter.format_message("user", user_input))

        event = Event(
            type="user.message",
            source="user",
            session_id=self.session.session_id,
            data={"content": final_content},
        )
        await self.event_manager.publish(event)

    async def handle_user_message(self, event: Event):
        content = event.data.get("content")
        if content and not content.startswith("/"):
            self._processing = True
            self.app.invalidate()
            self._current_send_task = asyncio.create_task(self.session.send(content))
            try:
                await self._current_send_task
            except asyncio.CancelledError:
                logger.info("Session send task cancelled")
            finally:
                self._current_send_task = None
                self._processing = False
                self.app.invalidate()

    async def handle_assistant_message(self, event: Event):
        content = event.data.get("content", "").strip()
        if content:
            formatted = self.formatter.format_message("assistant", content)
            self._add_to_history(formatted)

    async def handle_tool_call(self, event: Event):
        kind = event.data.get("kind", "unknown")
        detail = event.data.get("detail", "")
        formatted = self.formatter.format_tool_call(kind, detail)
        self._add_to_history(formatted)

    async def handle_subagent_event(self, event: Event):
        agent_name = event.data.get("agent_name", "unknown")
        status = event.type.split(".")[-1]
        
        if event.type == "subagent.started":
            self._active_agents.add(agent_name)
        else:
            self._active_agents.discard(agent_name)

        formatted = self.formatter.format_subagent_event(agent_name, status)
        self._add_to_history(formatted)
        self.app.invalidate()

    async def handle_session_updated(self, event: Event):
        self._tokens = event.data.get("token_count", self._tokens)
        self.app.invalidate()

    def _resolve_file_tags(self, text: str) -> str:
        tags = re.findall(r"@(\S+)", text)
        resolved_content = text

        for tag in tags:
            file_path = tag
            if os.path.exists(file_path) and os.path.isfile(file_path):
                try:
                    with open(file_path, "r") as f:
                        content = f.read()
                    resolved_content += f"\n\n--- File: {file_path} ---\n{content}\n---"
                except Exception as e:
                    logger.error(f"Failed to read file {file_path}: {e}")

        return resolved_content

    async def run(self):
        self._add_to_history("\x1b[34;1mWelcome to OAS v2!\x1b[0m")
        self._add_to_history("Type \x1b[36;1m/exit\x1b[0m to quit, \x1b[36;1m/debug\x1b[0m to toggle logs.\n")

        spinner_task = asyncio.create_task(self._spinner_task())

        try:
            await self.app.run_async()
        finally:
            self._should_stop = True
            spinner_task.cancel()
            try:
                await spinner_task
            except asyncio.CancelledError:
                pass

            # Publish session ended event
            await self.event_manager.publish(
                Event(
                    type="session.ended",
                    source="system",
                    session_id=self.session.session_id,
                )
            )
