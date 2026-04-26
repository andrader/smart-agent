import os
from typing import Optional
from copilot import CopilotClient, SubprocessConfig


class ClientManager:
    """
    Manages the lifecycle of the CopilotClient.
    Provides an async context manager for starting and stopping the client.
    """

    def __init__(self, github_token: Optional[str] = None):
        # Use provided token or fall back to environment variable
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN")

        # Initialize SubprocessConfig with the token and explicit CLI path
        config = SubprocessConfig(
            github_token=self.github_token,
            cli_path="/opt/homebrew/bin/copilot"
        )

        # Initialize the CopilotClient
        self.client = CopilotClient(config=config)

    async def __aenter__(self) -> CopilotClient:
        """
        Starts the CopilotClient when entering the context.
        """
        await self.client.__aenter__()
        return self.client

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """
        Stops the CopilotClient when exiting the context.
        """
        await self.client.__aexit__(exc_type, exc_val, exc_tb)
