# OAS TUI v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the OAS TUI into a professional power-user environment with autocomplete, status bar, animations, and integrated debugging.

**Architecture:** Refactor `TUIHandler` to use `prompt_toolkit.PromptSession`. Modularize UI components into specialized files for formatting, completion, and logging. Implement background tasks for status bar animations and file context resolution.

**Tech Stack:** `prompt_toolkit`, `rich`, `asyncio`, `logging`.

---

## File Structure

- `src/oas/ui/formatter.py`: (New) Rich-based rendering for assistant/user messages and debug logs.
- `src/oas/ui/completer.py`: (New) `prompt_toolkit` Completer for `/` commands and `@` file paths.
- `src/oas/ui/logger.py`: (New) Custom logging Handler to bridge `oas.*` logs to the TUI display.
- `src/oas/ui/tui.py`: (Modify) Core TUI loop refactored for `PromptSession`, status bar, and command parsing.
- `README.md`: (Update/Create) Project documentation.
- `docs/architecture.md`: (New) Architectural documentation.

---

### Task 1: Setup Dependencies

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Add prompt_toolkit and rich**

Run: `uv add prompt_toolkit rich`

- [ ] **Step 2: Verify installation**

Run: `uv run python -c "import prompt_toolkit; import rich; print('Success')"`
Expected: Success

- [ ] **Step 3: Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add prompt_toolkit and rich dependencies"
```

---

### Task 2: Documentation (README & Architecture)

**Files:**
- Create/Modify: `README.md`
- Create: `docs/architecture.md`

- [ ] **Step 1: Write README.md**

```markdown
# Orchestrator Agent System (OAS)

Local-first, asynchronous multi-agent platform using GitHub Copilot SDK.

## Features
- **Main Assistant**: Coordinates specialized subagents.
- **Subagents**: Background workers for memory cleaning and proactive planning.
- **Hierarchical Memory**: Short/Mid/Long-term storage with daily distillation.
- **Advanced TUI**: Power-user interface with autocomplete and status bar.

## Setup
1. `uv sync`
2. `export GITHUB_TOKEN=...`
3. `uv run python main.py`

## TUI Commands
- `/exit`: Quit the application.
- `/debug`: Toggle debug log visibility.
- `/clear`: Clear terminal screen.
- `@path/to/file`: Attach file content to context.
```

- [ ] **Step 2: Write docs/architecture.md**

(Detailed architecture based on PRD and Plan.md)

- [ ] **Step 3: Commit**

```bash
git add README.md docs/architecture.md
git commit -m "docs: add README and architecture documentation"
```

---

### Task 3: UI Formatter (Rich Integration)

**Files:**
- Create: `src/oas/ui/formatter.py`
- Test: `tests/test_formatter.py`

- [ ] **Step 1: Write the failing test**

```python
from src.oas.ui.formatter import TUIFormatter

def test_format_assistant_message():
    formatter = TUIFormatter()
    output = formatter.format_message("assistant", "Hello")
    assert "Assistant" in str(output)
    assert "Hello" in str(output)
```

- [ ] **Step 2: Run test to verify it fails**

- [ ] **Step 3: Implement TUIFormatter**

```python
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

class TUIFormatter:
    def __init__(self):
        self.console = Console()

    def format_message(self, role: str, content: str):
        if role == "assistant":
            return Panel(Text(content, style="green"), title="Assistant", border_style="blue")
        return f"[bold cyan]You:[/bold cyan] {content}"

    def format_log(self, record):
        return f"[dim]{record.timestamp} [{record.level}] {record.name}: {record.message}[/dim]"
```

- [ ] **Step 4: Run test to verify it passes**

- [ ] **Step 5: Commit**

```bash
git add src/oas/ui/formatter.py tests/test_formatter.py
git commit -m "feat: add TUIFormatter for Rich-based rendering"
```

---

### Task 4: UI Completer (Prompt-toolkit)

**Files:**
- Create: `src/oas/ui/completer.py`
- Test: `tests/test_completer.py`

- [ ] **Step 1: Write failing tests for OASCompleter**

```python
from prompt_toolkit.document import Document
from src.oas.ui.completer import OASCompleter

def test_completer_slash_commands():
    completer = OASCompleter()
    doc = Document("/")
    completions = list(completer.get_completions(doc, None))
    assert any(c.text == "exit" for c in completions)
```

- [ ] **Step 2: Run tests to verify failure**

- [ ] **Step 3: Implement OASCompleter**

```python
import os
from prompt_toolkit.completion import Completer, Completion

class OASCompleter(Completer):
    COMMANDS = ["exit", "debug", "clear", "models"]

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        if text.startswith("/"):
            cmd_text = text[1:]
            for cmd in self.COMMANDS:
                if cmd.startswith(cmd_text):
                    yield Completion(cmd, start_position=-len(cmd_text))
        
        if "@" in text:
            parts = text.split("@")
            path_prefix = parts[-1]
            # Simple file completion logic
            try:
                dirname = os.path.dirname(path_prefix) or "."
                basename = os.path.basename(path_prefix)
                if os.path.isdir(dirname):
                    for name in os.listdir(dirname):
                        if name.startswith(basename):
                            yield Completion(name, start_position=-len(basename))
            except Exception:
                pass
```

- [ ] **Step 4: Run tests to verify it passes**

- [ ] **Step 5: Commit**

```bash
git add src/oas/ui/completer.py tests/test_completer.py
git commit -m "feat: add OASCompleter for slash commands and file paths"
```

---

### Task 5: TUI Logging Handler

**Files:**
- Create: `src/oas/ui/logger.py`

- [ ] **Step 1: Implement TUILogHandler**

```python
import logging
from rich.console import Console

class TUILogHandler(logging.Handler):
    def __init__(self, console: Console):
        super().__init__()
        self.console = console
        self.enabled = False

    def emit(self, record):
        if not self.enabled:
            return
        try:
            msg = self.format(record)
            self.console.print(f"[dim grey]{msg}[/dim grey]")
        except Exception:
            self.handleError(record)
```

- [ ] **Step 2: Commit**

```bash
git add src/oas/ui/logger.py
git commit -m "feat: add TUILogHandler for debug mode integration"
```

---

### Task 6: TUIHandler Refactor (PromptSession & Animations)

**Files:**
- Modify: `src/oas/ui/tui.py`
- Test: `tests/test_tui_v2.py`

- [ ] **Step 1: Implement refactored TUIHandler**

- Include `PromptSession`.
- Implement `get_toolbar` for status bar.
- Implement `_animation_loop` for background spinner.
- Implement `/debug` and `@file` resolution.

```python
# (High-level implementation details to be used by agent)
# - Use PromptSession(completer=OASCompleter(), bottom_toolbar=self.get_toolbar)
# - Resolve @files by reading content and appending to Event data
# - Toggle log_handler.enabled on /debug
```

- [ ] **Step 2: Write tests for @file resolution and slash commands**

- [ ] **Step 3: Run tests and verify**

- [ ] **Step 4: Commit**

```bash
git add src/oas/ui/tui.py tests/test_tui_v2.py
git commit -m "feat: refactor TUIHandler with PromptSession and animations"
```

---

### Task 7: Final Integration & Verification

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Update main.py to pass Console to TUIHandler**

- [ ] **Step 2: Run full manual verification**
- Try `/debug`.
- Try `@AGENTS.md`.
- Observe status bar spinner.

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "chore: integrate TUI v2 into main entry point"
```
