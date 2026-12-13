import pytest


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Tests never touch the real log.json or the real Windows Run key."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    from somnowl import autostart
    monkeypatch.setattr(autostart, "set_enabled", lambda enabled: None)
    monkeypatch.setattr(autostart, "is_enabled", lambda: False)
