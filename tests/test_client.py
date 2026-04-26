import pytest
import os
from unittest.mock import AsyncMock, patch
from src.oas.client import ClientManager


@pytest.mark.asyncio
async def test_client_manager_initialization():
    # Test that ClientManager initializes CopilotClient with correct config
    with (
        patch("src.oas.client.CopilotClient") as MockClient,
        patch("src.oas.client.SubprocessConfig") as MockConfig,
    ):
        token = "test-token"
        with patch.dict(os.environ, {"GITHUB_TOKEN": token}):
            async with ClientManager():
                MockConfig.assert_called_once()
                # Check if github_token was passed to SubprocessConfig
                args, kwargs = MockConfig.call_args
                assert kwargs.get("github_token") == token

                MockClient.assert_called_once_with(config=MockConfig.return_value)


@pytest.mark.asyncio
async def test_client_manager_lifecycle():
    # Test that start() and stop() are called (via async context manager)
    mock_client_instance = AsyncMock()
    # Mock the async context manager behavior of CopilotClient if used
    mock_client_instance.__aenter__.return_value = mock_client_instance

    with patch("src.oas.client.CopilotClient", return_value=mock_client_instance):
        async with ClientManager() as client:
            assert client == mock_client_instance
            # If ClientManager uses CopilotClient's async context manager:
            mock_client_instance.__aenter__.assert_called_once()

        mock_client_instance.__aexit__.assert_called_once()


@pytest.mark.asyncio
async def test_client_manager_no_token():
    # Test initialization without GITHUB_TOKEN
    with (
        patch("src.oas.client.CopilotClient"),
        patch("src.oas.client.SubprocessConfig") as MockConfig,
    ):
        with patch.dict(os.environ, {}, clear=True):
            async with ClientManager():
                MockConfig.assert_called_once()
                args, kwargs = MockConfig.call_args
                assert kwargs.get("github_token") is None
