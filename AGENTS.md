# AGENTS.md - Orchestrator Agent System (OAS) Development Workflow

## 🤖 AI Agent Mandate
You are an expert software engineer implementing the Orchestrator Agent System. Your goal is to deliver high-quality, verified, and well-tested code following the project's strict engineering standards.

## 🛠 Tech Stack
- **Execution Engine**: GitHub Copilot Python SDK (programmatic `gh copilot`).
- **Logic**: Python 3.12+ (managed by `uv`).
- **Concurrency**: `asyncio` with in-memory Queues.
- **Storage**: SQLite (SQLModel), LanceDB (Vector), JSON-L.
- **Test Framework**: `pytest`, `pytest-asyncio`.

## 📜 Core Rules & Rules of Engagement
1. **TDD First**: No production code without a failing test first. Period.
2. **Subagent-Driven**: Delegate complex or batch tasks to specialized subagents.
3. **Adversarial Testing**: Use separate subagents to write and run tests against the implementation.
4. **Verification**: Never claim success without fresh verification evidence.
5. **Commits**: Atomic, single-purpose commits. Verify tests before committing.
6. **Documentation**: Always fetch documentation for external libraries (Copilot SDK, SQLModel, etc.) using `get-api-docs` or `defuddle` before writing code.
7. **Security**: Never log or commit secrets. Protect `.env` and `.git`.

## 🔄 Dev Workflow
1. **Research**: Map the task and fetch needed documentation.
2. **Strategy**: Plan the specific implementation and testing approach.
3. **Red**: Write a failing test that reproduces the requirement or bug.
4. **Green**: Write minimal code to make the test pass.
5. **Refactor**: Clean up the code while keeping tests green.
6. **Verify**: Run full test suite and linters.
7. **Commit**: `git commit -m "type: description"`

## 📂 Project Context
- `plan.md`: The single source of truth for the current implementation phase.
- `prd.md`: Product requirements and high-level architecture.
- `reference/`: Documentation snapshots for the Copilot SDK and other libraries.
- `src/`: Production code.
- `tests/`: Test suite.

## 📟 Common Commands
```bash
# Environment
uv sync
uv run <command>

# Testing
uv run pytest
uv run pytest <path_to_test>

# Linting/Formatting
uv run ruff check .
uv run ruff format .
```

## ⚠️ Safety
- Do not modify `.git` or `.env` files.
- Always check for file locks before editing workspace files (once the locking system is implemented).
