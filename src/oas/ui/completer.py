import os
from prompt_toolkit.completion import Completer, Completion


class OASCompleter(Completer):
    """
    Custom Completer for OAS TUI.
    Handles slash commands and file path autocompletion with '@' prefix.
    """

    commands = {
        "/exit": "Quit the application",
        "/debug": "Toggle debug log visibility",
        "/clear": "Clear terminal screen",
        "/models": "List available models",
        "/tasks": "List background agents and status",
    }

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor

        # Slash commands: only at the start of the input
        if text.startswith("/"):
            for cmd, desc in self.commands.items():
                if cmd.startswith(text):
                    yield Completion(
                        cmd, 
                        start_position=-len(text),
                        display=f"{cmd} - {desc}",
                        display_meta="Command"
                    )
            return

        # File tags: when input contains '@'
        if "@" in text:
            # Find the last @ and what follows it
            last_at_index = text.rfind("@")
            # Ensure it's not just an email or something similar by checking if it's at start or preceded by space
            if last_at_index == 0 or text[last_at_index - 1].isspace():
                path_part = text[last_at_index + 1 :]

                # Handle empty path_part (just "@")
                dirname = os.path.dirname(path_part)
                basename = os.path.basename(path_part)

                search_dir = dirname if dirname else "."
                if not search_dir:
                    search_dir = "."

                try:
                    if os.path.isdir(search_dir):
                        for name in os.listdir(search_dir):
                            if name.startswith(basename):
                                # Skip hidden files unless basename starts with .
                                if name.startswith(".") and not basename.startswith(
                                    "."
                                ):
                                    continue

                                if os.path.isdir(os.path.join(search_dir, name)):
                                    yield Completion(
                                        name + "/", 
                                        start_position=-len(basename),
                                        display_meta="Directory"
                                    )
                                else:
                                    yield Completion(
                                        name, 
                                        start_position=-len(basename),
                                        display_meta="File"
                                    )
                except OSError:
                    pass
