"""The owl reuses the ensemble ranges between refreshes. Check it still refreshes them.

A cache that silently stops updating looks exactly like a cache that works, so
each way out of it gets a test.
"""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from somnowl.pet.app import PetWindow
from somnowl.store import Log

app = QApplication.instance() or QApplication([])


def _window(monkeypatch) -> PetWindow:
    monkeypatch.setattr(Log, "save", lambda self, path=None: None)
    log = Log()
    log.go_to_sleep(datetime.now() - timedelta(hours=20))
    log.wake_up(datetime.now() - timedelta(hours=12))
    log.add_drink(100, "Coffee", datetime.now() - timedelta(hours=4))
    win = PetWindow(log)
    win._maybe_nudge = lambda: None
    return win


def test_an_ordinary_refresh_reuses_the_ranges(monkeypatch):
    win = _window(monkeypatch)
    computed = win._spans_at
    assert computed is not None  # the window starts with ranges
    for _ in range(5):
        win.refresh()
    assert win._spans_at == computed  # none of those recomputed
    assert win.reading.gate_span is not None  # but the reading still carries them


def test_the_ranges_are_redone_once_they_are_old(monkeypatch):
    win = _window(monkeypatch)
    win._spans_at -= PetWindow.SPAN_MAX_AGE + timedelta(seconds=1)
    stale = win._spans_at
    win.refresh()
    assert win._spans_at > stale


def test_logging_a_drink_throws_the_ranges_away(monkeypatch):
    win = _window(monkeypatch)
    before = win._spans
    win.log.add_drink(200, "Energy drink")
    win._commit()
    assert win._spans != before


def test_a_point_that_drifts_outside_its_range_forces_a_redo(monkeypatch):
    win = _window(monkeypatch)
    _, clear, hidden = win._spans
    far = win._spans_at - timedelta(hours=9)
    win._spans = ((far, far + timedelta(minutes=1)), clear, hidden)  # fresh but wrong
    win.refresh()
    low, high = win.reading.gate_span
    assert low <= win.reading.gate_opens <= high
