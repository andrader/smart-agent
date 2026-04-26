# PRD - Orchestrator Agent System (OAS)

## 1. Overview
The Orchestrator Agent System (OAS) is a local-first, asynchronous multi-agent platform. It features a central **Main Assistant** (Orchestrator) that coordinates specialized **Subagents** to perform complex, long-running tasks. The system prioritizes privacy, local memory persistence, and robust workspace management.

## 2. Goals
- **Autonomous Coordination**: Enable a main agent to delegate tasks to background subagents.
- **Hierarchical Memory**: Implement a tiered memory system (Short/Mid/Long-term) with daily consolidation.
- **Multi-Channel Interface**: Support TUI (local) and Telegram (remote) interaction.
- **Local-First**: Primary storage and execution occur on the user's machine.

## 3. Architecture

### 3.1 Stack
- **Execution Engine**: GitHub Copilot Python SDK (programmatic wrapper for `gh copilot`).
- **Logic/Orchestration**: Python 3.12 with `asyncio`.
- **Communication**: `asyncio.Queue` for internal agent-to-agent messaging.
- **Storage**:
    - **Relational**: SQLite (via SQLModel) for session metadata and structured facts.
    - **Vector/Graph**: Local vector store (e.g., LanceDB) for semantic memory retrieval.
    - **Filesystem**: JSON-L for raw history and `.txt` for consolidated paradigms/heuristics.

### 3.2 System Components Flow (ASCII)

```text
+------------------+      +-----------------------+      +-------------------+
|  User Interface  | <--> |    Main Assistant     | <--> |   Subagent Mgr    |
| (TUI / Telegram) |      |    (Orchestrator)     |      | (asyncio loop)    |
+------------------+      +-----------+-----------+      +---------+---------+
                                      |                            |
                                      v                            v
                          +-----------+-----------+      +---------+---------+
                          |   Memory Manager      |      |   Subagent(s)     |
                          | (Tiers, Graph, Cons.) |      | (Persistent/Eph.) |
                          +-----------+-----------+      +---------+---------+
                                      |                            |
                                      v                            v
                          +-----------+-----------+      +---------+---------+
                          |   Local Storage       |      | Workspace (Files) |
                          | (SQLite, Vector, FS)  | <--> | (with File Locks) |
                          +-----------------------+      +-------------------+
```

## 4. Features & Requirements

### 4.1 Orchestrator (Main Assistant)
- **Role**: Primary decision-maker and user contact.
- **Capability**:
    - Manage SDK sessions (Infinite Sessions enabled).
    - Handle tool permissions (approving/denying subagent actions).
    - Dispatch tasks to `asyncio.Queue`.
    - Retrieve context from the Memory Manager before responding.

### 4.2 Subagents
- **Persistent Agents**:
    - **Memory Cleaner**: Consolidates daily logs into facts/lessons.
    - **Proactive Assistant**: Monitors calendar/tasks and suggests plans.
- **Ephemeral Agents**: Spawned for one-off tasks (e.g., "Research X", "Fix bug in Y").
- **Constraints**: Total concurrent subagents limited by configuration.
- **Isolation**: Each persistent agent has its own SDK `session_id` and isolated state.

### 4.3 Memory Tiers
- **Short-term**: Full interaction logs (Today/Yesterday).
- **Mid-term**: Summaries of the last 7-30 days.
- **Long-term**: Permanent "Facts", "Mental Models", and "Heuristics".
- **Reset Logic**: Every 24h, the `Memory Cleaner` runs to "dump" the day's logs, extract signal, and clear the active LLM context.

### 4.4 Workspace Safety
- **File Locking**: A custom `FileLock` utility to prevent two agents from writing to the same file at once.
- **Sandboxing**: Subagents operate within the project's root directory.

## 5. SDK Capabilities & Constraints Integration
- **Infinite Sessions**: Used for all persistent agents to handle background compaction.
- **Custom Tools**: Defined via Pydantic; includes `FileLock` awareness.
- **UI Elicitation**: Used in TUI mode for high-fidelity user prompts.
- **BYOK Support**: Allows switching to local models (Ollama) if privacy or cost is a concern.
- **Public Preview Warning**: The system must use a pinned version of the Copilot SDK to avoid breaking changes.

## 6. Sequence Flow: Task Delegation

```text
User -> Orchestrator: "Investigate this bug and fix it."
Orchestrator -> SubagentMgr: Create Ephemeral Subagent(id=fix_bug)
SubagentMgr -> Subagent: Start session
Subagent -> Workspace: read_file (check lock)
Subagent -> Workspace: edit_file (acquire lock)
Subagent -> SubagentMgr: Event(status=done, result=fixed)
SubagentMgr -> Orchestrator: "Subagent finished 'fix_bug'"
Orchestrator -> User: "I've fixed the bug in file.py."
```

## 7. Future Extensions
- **Multi-modal**: Support for image analysis via the SDK's `attachments` feature.
- **Telemetry**: Export traces to OpenTelemetry for performance debugging.
- **Agent-to-Agent Async**: Direct message passing between subagents via the central Queue.
