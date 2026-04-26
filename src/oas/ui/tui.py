import asyncio
import logging
import os
import re
from io import StringIO
from typing import Set

from prompt_toolkit import PromptSession, print_formatted_text, ANSI
from prompt_toolkit.patch_stdout import patch_stdout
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
        self._active_agents: Set[str] = set()
        self._tokens = 0
        self._spinner_idx = 0
        self._spin_chars = ["|", "/", "-", "\\"]

        # UI Components
        # Use a dedicated console for formatting with fixed width to prevent wrapping issues
        self._render_console = Console(force_terminal=True, width=100)
        self.formatter = TUIFormatter()
        self.completer = OASCompleter()
        self.session_prompt = PromptSession(completer=self.completer)

        # Logging integration
        self.log_handler = TUILogHandler(self._render_console)
        root_logger = logging.getLogger()
        root_logger.addHandler(self.log_handler)

        # Subscriptions
        self.event_manager.subscribe("assistant.message", self.handle_assistant_message)
        self.event_manager.subscribe("user.message", self.handle_user_message)
        self.event_manager.subscribe("subagent.started", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.completed", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.error", self.handle_subagent_event)
        self.event_manager.subscribe("session.updated", self.handle_session_updated)

        self._setup_session_bridge()

    def _setup_session_bridge(self):
        from copilot.generated.session_events import AssistantMessageData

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

        self.session.on(on_session_event)

    def _render_to_ansi(self, renderable) -> ANSI:
        """Convert a Rich renderable to a prompt_toolkit ANSI object."""
        with StringIO() as buf:
            # We use a fresh console with force_terminal=True to get raw ANSI codes
            console = Console(file=buf, force_terminal=True, width=self._render_console.width)
            console.print(renderable)
            return ANSI(buf.getvalue())

    def _get_bottom_toolbar(self):
        spinner = self._spin_chars[self._spinner_idx % len(self._spin_chars)]
        model = self.session.model if hasattr(self.session, "model") else "unknown"
        cwd = os.path.basename(os.getcwd())
        agents = (
            f" | Agents: {', '.join(self._active_agents)}"
            if self._active_agents
            else ""
        )

        return [
            ("ansicyan bold", f" {spinner} "),
            ("ansigreen bold", f"Model: {model} | "),
            ("ansiyellow bold", f"Context: {self._tokens} tokens | "),
            ("ansiblue bold", f"CWD: {cwd}"),
            ("ansimagenta bold", agents),
        ]

    async def _spinner_task(self):
        while not self._should_stop:
            self._spinner_idx += 1
            await asyncio.sleep(0.1)

    async def handle_user_message(self, event: Event):
        content = event.data.get("content")
        if content and not content.startswith("/"):
            await self.session.send(content)

    async def handle_assistant_message(self, event: Event):
        content = event.data.get("content", "")
        formatted = self.formatter.format_message("assistant", content)
        # Use prompt_toolkit's print_formatted_text to avoid ANSI artifacts
        print_formatted_text(self._render_to_ansi(formatted))

    async def handle_subagent_event(self, event: Event):
        agent_name = event.data.get("agent_name", "unknown")
        if event.type == "subagent.started":
            self._active_agents.add(agent_name)
        else:
            self._active_agents.discard(agent_name)

        status = event.type.split(".")[-1]
        logger.info(f"Subagent {agent_name} {status}")

    async def handle_session_updated(self, event: Event):
        self._tokens = event.data.get("token_count", self._tokens)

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
        print_formatted_text(self._render_to_ansi("[bold blue]Welcome to OAS v2![/bold blue]"))
        print_formatted_text(self._render_to_ansi(
            "Type [bold cyan]/exit[/bold cyan] to quit, [bold cyan]/debug[/bold cyan] to toggle logs.\n"
        ))

        # Start animation task
        spinner_task = asyncio.create_task(self._spinner_task())

        while not self._should_stop:
            try:
                # patch_stdout ensures that prints happen above the prompt
                with patch_stdout():
                    user_input = await self.session_prompt.prompt_async(
                        "You: ",
                        bottom_toolbar=self._get_bottom_toolbar,
                        refresh_interval=0.1,
                    )

                if not user_input:
                    continue

                if user_input.startswith("/"):
                    cmd = user_input.split()[0].lower()
                    if cmd == "/exit":
                        self._should_stop = True
                        break
                    elif cmd == "/debug":
                        self.log_handler.enabled = not self.log_handler.enabled
                        status = "enabled" if self.log_handler.enabled else "disabled"
                        print_formatted_text(ANSI(f"\x1b[90mDebug mode {status}.\x1b[0m"))
                        continue
                    elif cmd == "/clear":
                        self._render_console.clear()
                        continue
                    elif cmd == "/models":
                        print_formatted_text(ANSI(
                            "\x1b[90mAvailable models: gpt-4.1, gpt-3.5-turbo\x1b[0m"
                        ))
                        continue

                # Resolve file tags
                final_content = self._resolve_file_tags(user_input)

                # Publish user message event
                event = Event(
                    type="user.message",
                    source="user",
                    session_id=self.session.session_id,
                    data={"content": final_content},
                )
                await self.event_manager.publish(event)

            except EOFError:
                self._should_stop = True
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in TUI loop: {e}")
                print_formatted_text(ANSI(f"\x1b[31;1mError:\x1b[0m {e}"))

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

        print_formatted_text(self._render_to_ansi("[bold blue]Goodbye![/bold blue]"))
