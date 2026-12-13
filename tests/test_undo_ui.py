"""Undo description, quick-log chips, toast timing and the tray icon variants."""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from somnowl.pet import icons
from somnowl.pet.app import PetWindow
from somnowl.pet.toast import T_TOAST, TICK, UndoToast
from somnowl.store import Log

app = QApplication.instance() or QApplication([])
T = datetime(2026, 12, 12, 20, 0)


def test_last_entry_names_what_undo_removes():
    log = Log()
    assert log.last_entry() is None
    log.go_to_sleep(T.replace(day=11, hour=23, minute=10))
    assert log.last_entry() == ("Bedtime", T.replace(day=11, hour=23, minute=10))
    log.wake_up(T.replace(hour=7))
    assert log.last_entry() == ("Wake-up", T.replace(hour=7))
    log.add_drink(100, "Club-Mate (500 ml)", T.replace(hour=17, minute=2))
    assert log.last_entry() == ("Club-Mate", T.replace(hour=17, minute=2))
    assert log.undo() == "drink" and log.last_entry()[0] == "Wake-up"


def test_recent_drinks_are_distinct_newest_first():
    log = Log()
    for mg, label in [(80, "Espresso"), (100, "Club-Mate"), (80, "Espresso"), (50, "Tea"), (32, "Cola")]:
        log.add_drink(mg, label, T)
    assert log.recent_drinks() == [("Cola", 32), ("Tea", 50), ("Espresso", 80)]


def test_toast_hides_after_6s_and_pauses_on_hover():
    t = UndoToast(lambda: None)
    t.show_logged("Club-Mate", 100, T, QRect(500, 400, 256, 300))
    assert t.isVisible() and t.width() == 306
    t._hover = True
    for _ in range(T_TOAST // TICK + 5):
        t._tick()
    assert t.isVisible()  # paused
    t._hover = False
    for _ in range(T_TOAST // TICK):
        t._tick()
    assert not t.isVisible()


def test_toast_sits_above_the_pet_or_below_near_the_top():
    t = UndoToast(lambda: None)
    t.show_logged("Espresso", 80, T, QRect(500, 400, 256, 300))
    assert t.geometry().bottom() < 400 - 8 + 6  # drop shadow may overlap the gap
    t.show_logged("Espresso", 80, T, QRect(500, 0, 256, 300))
    assert t.geometry().top() > 300


def test_undo_from_window_shows_removed(monkeypatch):
    monkeypatch.setattr(Log, "save", lambda self, path=None: None)
    win = PetWindow(Log())
    win._log_drink(100, "Club-Mate (500 ml)")
    assert win.toast.title.text() == "Logged Club-Mate" and win.toast.undo_btn.isVisibleTo(win.toast)
    win.toast.undo_btn.click()
    assert win.log.drinks == [] and win.toast.title.text() == "Removed Club-Mate."
    assert not win.toast.undo_btn.isVisibleTo(win.toast)


def test_pause_nudge_tonight_snoozes_until_six(monkeypatch):
    win = PetWindow(Log())
    win._toggle_nudge_pause()
    assert win._snoozed_until.hour == 6 and win._nudge_paused()
    win._toggle_nudge_pause()
    assert not win._nudge_paused()


def _px(pm, x, y) -> QColor:
    return QImage(pm.toImage()).pixelColor(x, y)


def test_tray_icon_variants():
    awake, hidden, asleep = icons.owl_pixmap(), icons.owl_pixmap(hidden=True), icons.owl_pixmap(asleep=True)
    assert _px(awake, 13, 13) != icons.HIDDEN and _px(hidden, 13, 13) == icons.HIDDEN
    assert _px(awake, 4, 6) == icons.OWL_EYE and _px(asleep, 4, 6) != icons.OWL_EYE
    sizes = icons.tray_icon().availableSizes()
    assert {s.width() for s in sizes} == {16, 32}


def test_toast_undo_reverts_its_own_drink_and_delete_undo_restores(monkeypatch):
    monkeypatch.setattr(Log, "save", lambda self, path=None: None)
    win = PetWindow(Log())
    win._log_drink(80, "Espresso")
    first = win.toast._on_undo
    win._log_drink(100, "Club-Mate (500 ml)")
    first()  # the older toast's Undo removes the Espresso, not the newest drink
    assert [d["label"] for d in win.log.drinks] == ["Club-Mate (500 ml)"]
    win._delete_drink(0)
    win._undo()  # Ctrl+Z after a delete brings it back instead of removing another drink
    assert [d["label"] for d in win.log.drinks] == ["Club-Mate (500 ml)"]


def test_nudge_window_and_close(monkeypatch):
    win = PetWindow(Log())
    win.log.settings.nudge_time = "23:30"
    at = lambda h, m=0, d=12: win._nudge_window_start(datetime(2026, 12, d, h, m))
    assert at(23, 45) == datetime(2026, 12, 12, 23, 30)
    assert at(2, 0, 13) == datetime(2026, 12, 12, 23, 30)
    assert at(12) is None and at(6, 0, 13) is None
    win.log.settings.nudge_time = "03:00"
    assert at(3, 10) == datetime(2026, 12, 12, 3, 0) and at(2) is None
    monkeypatch.setattr(PetWindow, "_nudge_window_start", lambda self, now: now - timedelta(minutes=5))
    win._maybe_nudge()
    assert win._nudge is not None
    win._nudge.close()  # Alt+F4 counts as a snooze, so the nudge can come back later
    assert win._nudge is None and win._nudge_paused()


def test_night_nudge_time_is_not_active_during_the_day():
    win = PetWindow(Log())
    win.log.settings.nudge_time = "03:00"
    for h in (7, 14, 21, 23):
        assert win._nudge_window_start(datetime(2026, 12, 12, h)) is None


def test_hiding_the_owl_says_how_to_get_it_back():
    win = PetWindow(Log())
    win.show()
    win._toggle_owl()
    assert not win.isVisible() and win.toast.isVisible()
    assert win.toast.title.text() == "Owl hidden" and "tray" in win.toast.caption.text()
    assert not win.toast.undo_btn.isVisibleTo(win.toast)
    win._toggle_owl()
    assert win.isVisible()
