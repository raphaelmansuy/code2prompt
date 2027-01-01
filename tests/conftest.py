import pytest


@pytest.fixture(autouse=True)
def isolate_clipboard(monkeypatch):
    """Keep CLI tests from overwriting the developer's clipboard."""
    monkeypatch.setattr("pyperclip.copy", lambda value: None)
