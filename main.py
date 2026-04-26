import asyncio
import logging
from src.oas.client import ClientManager
from src.oas.events import EventManager
from src.oas.memory.manager import MemoryManager
from src.oas.agents.memory_cleaner import MemoryCleaner
from src.oas.agents.proactive import ProactiveAssistant
from src.oas.ui.tui import TUIHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    filename="oas.log",
)
logger = logging.getLogger(__name__)


async def main():
    logger.info("Starting OAS...")

    # Initialize Core Components
    event_manager = EventManager()
    memory_manager = MemoryManager(db_url="sqlite+aiosqlite:///oas_memory.db")
    await memory_manager.initialize_db()

    # Start Event Loop
    event_loop_task = asyncio.create_task(event_manager.start())

    # Initialize Subagents
    memory_cleaner = MemoryCleaner(event_manager, memory_manager)
    proactive_assistant = ProactiveAssistant(event_manager)

    # Start Subagents
    memory_cleaner.start()
    proactive_assistant.start()

    # Start Copilot Client and Session
    async with ClientManager() as client:
        from copilot.session import PermissionHandler

        async with await client.create_session(
            model="gpt-4.1", on_permission_request=PermissionHandler.approve_all
        ) as session:
            # Initialize TUI v2
            tui = TUIHandler(client, session, event_manager)

            # Run TUI (this blocks until user exits)
            await tui.run()

    # Cleanup
    memory_cleaner.stop()
    await proactive_assistant.stop()
    await event_manager.stop()
    await event_loop_task

    logger.info("OAS stopped.")


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received, shutting down...")
    finally:
        # Give some time for background tasks to finish or be cancelled
        loop.close()
