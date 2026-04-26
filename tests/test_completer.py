import pytest
from prompt_toolkit.document import Document
from src.oas.ui.completer import OASCompleter
import os

def test_slash_command_completion():
    completer = OASCompleter()
    
    # Test start of slash command
    doc = Document("/")
    completions = list(completer.get_completions(doc, None))
    texts = [c.text for c in completions]
    assert "/exit" in texts
    assert "/debug" in texts
    assert "/clear" in texts
    assert "/models" in texts

    # Test partial slash command
    doc = Document("/ex")
    completions = list(completer.get_completions(doc, None))
    texts = [c.text for c in completions]
    assert "/exit" in texts
    assert "/debug" not in texts

def test_file_tag_completion(tmp_path):
    # Change directory to tmp_path to test relative path completions
    original_dir = os.getcwd()
    os.chdir(tmp_path)
    try:
        # Create some files and directories
        (tmp_path / "test_file.txt").write_text("test")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "inner_file.py").write_text("test")

        completer = OASCompleter()

        # Test @ prefix
        doc = Document("@")
        completions = list(completer.get_completions(doc, None))
        texts = [c.text for c in completions]
        assert "test_file.txt" in texts
        assert "subdir/" in texts

        # Test partial path
        doc = Document("@te")
        completions = list(completer.get_completions(doc, None))
        texts = [c.text for c in completions]
        assert "test_file.txt" in texts
        assert "subdir/" not in texts

        # Test subdirectory path
        doc = Document("@subdir/")
        completions = list(completer.get_completions(doc, None))
        texts = [c.text for c in completions]
        assert "inner_file.py" in texts

        # Test @ after space
        doc = Document("Look at @")
        completions = list(completer.get_completions(doc, None))
        texts = [c.text for c in completions]
        assert "test_file.txt" in texts
    finally:
        os.chdir(original_dir)

def test_no_completion():
    completer = OASCompleter()
    doc = Document("just some text")
    completions = list(completer.get_completions(doc, None))
    assert len(completions) == 0
