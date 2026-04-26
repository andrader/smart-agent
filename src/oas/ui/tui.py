import asyncio
import logging
from copilot import CopilotClient
from copilot.session import CopilotSession
from src.oas.events import EventManager, Event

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

        # Subscribe to assistant messages and subagent events
        self.event_manager.subscribe("assistant.message", self.handle_assistant_message)
        self.event_manager.subscribe("subagent.started", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.completed", self.handle_subagent_event)
        self.event_manager.subscribe("subagent.error", self.handle_subagent_event)

    async def handle_assistant_message(self, event: Event):
        content = event.data.get("content", "")
        print(f"Assistant: {content}")

    async def handle_subagent_event(self, event: Event):
        agent_name = event.data.get("agent_name", "unknown")
        status = event.type.split(".")[-1]
        print(f"[{agent_name}] {status}")

    async def run(self):
        logger.info("TUI starting...")
        print("Welcome to OAS! Type 'exit' to quit.")

        while not self._should_stop:
            try:
                # Check for UI elicitation capability
                ui_caps = getattr(self.session, "capabilities", {}).get("ui", {})
                if ui_caps.get("elicitation"):
                    # Use Copilot SDK UI elicitation for input
                    user_input = await self.session.ui.input("You: ")
                else:
                    # Fallback to standard input if UI elicitation is not supported
                    # Note: input() is blocking, but in a local TUI this is often acceptable
                    # for a single-threaded loop, though ideally we'd use an async alternative
                    user_input = await asyncio.get_event_loop().run_in_executor(
                        None, lambda: input("You: ")
                    )

                if not user_input or user_input.lower() in ["exit", "quit"]:
                    self._should_stop = True
                    break

                # Publish user message event
                event = Event(
                    type="user.message",
                    source="user",
                    session_id=self.session.session_id,
                    data={"content": user_input},
                )
                await self.event_manager.publish(event)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in TUI loop: {e}")
                print(f"Error: {e}")
                break

        logger.info("TUI stopped.")
