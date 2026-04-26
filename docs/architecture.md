# OAS Architecture Documentation

This document details the system layers and components of the Orchestrator Agent System (OAS).

## System Layers

### 1. Orchestration
The orchestration layer manages the lifecycle and execution of agents.

- **CopilotClient**: The core execution engine provided by the GitHub Copilot Python SDK. It handles LLM interactions, streaming, and tool execution.
- **ClientManager**: A management wrapper that handles the initialization, configuration (using `SubprocessConfig`), and graceful shutdown of the `CopilotClient` using async context managers.

### 2. Event System
OAS uses an asynchronous event-driven architecture for decoupled communication between components.

- **asyncio.Queue**: Provides the underlying thread-safe, asynchronous FIFO queue for message passing.
- **EventManager**: The central hub for event distribution. It allows components to `subscribe` to specific event types and `publish` events (using the `Event` model) system-wide.

### 3. Memory
The memory system provides tiered persistence to maintain context across sessions without overwhelming the LLM's context window.

- **Tiered Storage**:
    - **Short-term**: Full interaction logs for the current session.
    - **Mid-term**: Summaries of recent history (7-30 days).
    - **Long-term**: Permanent facts, heuristics, and "mental models".
- **SQLite/SQLModel**: The relational backend used for storing session metadata, structured facts, and hierarchical memory records.
- **MemoryCleaner**: A persistent subagent responsible for daily consolidation. It extracts "signal" from raw logs, updates the knowledge base, and prunes old context.

### 4. UI
The interface layer through which users interact with the system.

- **TUIHandler**: Manages the terminal-based user interface. It handles user input, command parsing, and streaming response rendering.
- **TUI v2 Upgrade**: (In Progress) Enhancements focused on a richer terminal experience, improved interactive components, and better visualization of subagent background tasks.
