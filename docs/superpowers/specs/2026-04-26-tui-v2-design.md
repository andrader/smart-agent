# Spec: OAS TUI v2 (Enhanced Prompt Loop)

## 1. Overview
The OAS TUI v2 upgrades the existing terminal interface into a power-user environment. It introduces `prompt_toolkit` for a rich input experience, integrated debugging, and proactive context management through file tagging.

## 2. Goals
- **Enhanced Input**: Autocomplete for commands and file paths.
- **Observability**: A real-time status bar and an integrated debug mode for event tracing.
- **Context Injection**: Easy inclusion of local files into assistant queries using the `@file` syntax.
- **Polish**: Terminal-based animations for background subagent status.

## 3. Architecture Changes

### 3.1 UI Module Refactor
The `src/oas/ui/` package will be expanded:
- `tui.py`: Main orchestrator for the UI loop.
- `completer.py`: Custom `prompt_toolkit` Completer for `/` and `@` triggers.
- `formatter.py`: `Rich`-based rendering logic for messages and logs.
- `logger.py`: Custom logging handler to bridge internal logs to the terminal output.

### 3.2 Input Processing Flow
1. **Prompt**: `PromptSession` captures user input.
2. **Parsing**:
   - If starts with `/`: Execute local TUI command (e.g., toggle debug).
   - If contains `@path`: Resolve file path, read content, and attach to event data.
3. **Dispatch**: Publish `user.message` to the `EventManager`.

### 3.3 Event-Driven Status Bar
The `bottom_toolbar` will be updated by listening to `EventManager` signals:
- `subagent.*`: Updates the spinner and active agent list.
- `session.updated`: Updates token usage and model info.

## 4. Features

### 4.1 Debug Mode
- **Toggle**: `/debug` command.
- **Behavior**: When active, a custom logging handler intercepting `oas.*` logs will print formatted records (timestamp, level, module, message) to the console.

### 4.2 Autocomplete & Commands
- **Slash Commands**: `/exit`, `/debug`, `/clear`, `/models`.
- **File Autocomplete**: Scans local directory for paths starting with `@`.
- **Model Autocomplete**: Suggests models available in the current Copilot session.

### 4.3 Animations
- **Spinners**: A `TUIHandler` background task will rotate ASCII characters (`| / - \`) in the status bar whenever the event manager indicates active subagent work.

## 5. Documentation
- **README.md**: Full project overview, setup, and usage.
- **docs/architecture.md**: Detailed breakdown of the OAS orchestration, memory, and event layers.

## 6. Testing Strategy
- **Unit Tests**: Mock `prompt_toolkit` session to verify autocomplete logic and command parsing.
- **Integration Tests**: Verify that `@file` tags correctly result in file content being attached to published events.
