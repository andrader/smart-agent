# Agent System Architecture Plan

## 1. Objective
Design and implement a robust, local-first agent orchestration system. A main assistant agent will coordinate multiple specialized subagents (persistent and ephemeral) to handle complex tasks asynchronously. The system will interface with users via TUI (Text User Interface) and Telegram.

## 2. Core Architecture & Stack
- **Language/Environment**: Python 3.12+, managed by `uv` (satisfies the Copilot SDK requirement of Python 3.11+).
- **Core SDK (Execution Engine)**: GitHub Copilot Python SDK.
  - Acts as a programmatic wrapper around the GitHub CLI (`gh copilot`).
  - Supports streaming, custom tools, and "Infinite Sessions" for state persistence.
  - **Feature Limitation**: The SDK is in Public Preview; APIs are unstable and require pinning versions. It requires the GitHub CLI to be installed locally.
- **Concurrency & Communication**: `asyncio` with in-memory Queues for lightweight, non-blocking agent-to-agent message passing and event signaling.
- **Storage & Memory Tiering**: A hybrid approach combining local Files, SQLite (via SQLModel), and a local Vector/Graph database (e.g., LanceDB) to support hierarchical memory tiers.

## 3. Memory Management System
The main assistant will maintain context through a structured memory system, heavily relying on a daily reset/dump process to prevent context bloat.
- **Time-based History Tiers**:
  - *Short-term*: Today, Yesterday (Full logs via SDK Infinite Sessions).
  - *Mid-term*: Week, Month (Summaries).
  - *Long-term*: Full history, annotated with "important events".
- **Knowledge Base**: Structured storage for Facts, Lessons, Mental Models, Heuristics, and Core Paradigms.
- **Graph State**: A relational graph tracking entities, concepts, and ongoing tasks.
- **Daily Consolidation**: An automated process (Memory Cleaner subagent) that runs at the end of the day to summarize interactions, extract facts, update the graph/vector DB, and clear the active context window.

## 4. Main Assistant (Orchestrator)
The primary entry point for the user. Its responsibilities include:
- Processing user inputs from TUI and Telegram channels.
- Leveraging SDK UI Elicitation methods (`session.ui.confirm`, `select`, `input`) for the TUI.
- **Tool Permissions**: Managing `on_permission_request` handlers for all subagents to ensure user control over shell/write operations.
- **Subagent Management**: Spawning, terminating, and limiting the total number of active subagents (background tasks).
- Handling asynchronous events/callbacks from subagents (e.g., when a task is done or needs input).

## 5. Subagents Architecture
Subagents run in the background (non-blocking) and communicate via `asyncio.Queue` events. A global **File Lock System** ensures multiple agents do not edit the same workspace files concurrently.

### 5.1 Persistent Subagents
Long-running agents with isolated terminals and continued context (enabled by SDK `session_id` persistence).
- **Memory Cleaner**: Consolidates memory and updates the vector/graph DB.
- **Proactive Assistant**: Runs periodically to plan the next day/week, keep track of pending items, and manage integrations.

### 5.2 Ephemeral Subagents
Short-lived agents spun up for specific, isolated tasks.
- Created with a blank or highly specific context.
- Equipped with specialized tools (e.g., web search, specific CLI tools).
- Destroyed immediately upon task completion.

## 6. Implementation Phases
- **Phase 1: Foundation**: Set up `uv` project, verify `gh` CLI, initialize `CopilotClient`, and create the basic SQLite schema.
- **Phase 2: Communication**: Build the `asyncio` event loop and message queue for agent-to-agent signaling. Implement the File Lock utility.
- **Phase 3: Memory System**: Implement the tiered storage and the daily consolidation logic using a dedicated Memory Cleaner subagent.
- **Phase 4: Default Subagents**: Develop the Proactive Assistant using Pydantic for tool definition and `on_permission_request` for safety.
- **Phase 5: Interfaces**: Connect the TUI (interactive shell) and Telegram bot. Enable OpenTelemetry for tracing.

## 7. Verification & Safety
- **State Integrity**: Unit tests for the File Lock system.
- **Manual Lifecycle**: Ensure `client.stop()` and `session.disconnect()` are called to prevent orphaned CLI processes.
- **Permission Safety**: Verify that `on_permission_request` correctly blocks unauthorized shell commands by default.
