# Orchestrator Agent System (OAS)

A local-first, asynchronous multi-agent platform powered by the GitHub Copilot Python SDK. OAS features a central **Main Assistant** (Orchestrator) that coordinates specialized **Subagents** to perform complex, long-running tasks while prioritizing privacy and robust workspace management.

## Features

- **Main Assistant**: Central orchestrator managing SDK sessions and dispatching tasks.
- **Subagents**: Specialized background agents (e.g., Memory Cleaner, Proactive Assistant) for autonomous operations.
- **Memory**: Hierarchical tiered storage (Short, Mid, and Long-term) with daily consolidation.
- **TUI**: A powerful Text User Interface for local interaction and real-time feedback.

## Setup

1. **Install Dependencies**:
   Ensure you have `uv` installed, then run:
   ```bash
   uv sync
   ```

2. **Configure Environment**:
   Export your GitHub token (ensure you have the GitHub CLI installed and authenticated):
   ```bash
   export GITHUB_TOKEN=your_token_here
   ```

3. **Run the System**:
   ```bash
   uv run python main.py
   ```

## TUI Commands Summary

- `/exit`: Gracefully quit the application.
- `/debug`: Toggle debug mode for verbose logging.
- `/clear`: Clear the terminal screen.
- `@file`: Reference and attach a file's content to the conversation context.

## Documentation

For more detailed information, see the [Architecture Documentation](docs/architecture.md).
