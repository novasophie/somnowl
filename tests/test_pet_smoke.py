"""Construct and render the Qt pieces offscreen, so a broken widget fails CI, not the demo."""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPoint, QPointF, QTime
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from somnowl.pet.app import PetWindow
from somnowl.pet.settings import SettingsDialog
from somnowl.store import Log, Settings

app = QApplication.instance() or QApplication([])


def test_window_renders_awake_asleep_and_hopping(monkeypatch):
    monkeypatch.setattr("somnowl.pet.owl.animations_enabled", lambda: True)  # hop is off under reduced motion
    log = Log()
    log.go_to_sleep(datetime.now() - timedelta(hours=1))
    win = PetWindow(log)
    win.owl.hop()
    for _ in range(4):
        win.owl._animate()
    assert win.owl._hop_offset() > 0
    assert not win.grab().isNull()
    log.wake_up()
    win.refresh()
    assert not win.grab().isNull()


def test_offscreen_saved_position_falls_back_to_a_screen():
    log = Log(settings=Settings(window_pos=[99999, 99999], position_locked=True))
    win = PetWindow(log)
    assert win.screen().availableGeometry().contains(win.geometry().center())


def test_settings_dialog_validates_and_applies(monkeypatch):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warned.append(a))
    s = Settings()
    d = SettingsDialog(s)
    assert not d.grab().isNull()
    d.bed.setTime(QTime(23, 0))
    d.wake.setTime(QTime(0, 30))  # 1.5 h of sleep: rejected, settings untouched
    d.accept()
    assert warned and s.usual_wake == 7.0
    d.bed.setTime(QTime(0, 30))
    d.wake.setTime(QTime(8, 30))
    d.nudge_on.setChecked(False)
    d.accept()
    assert (s.usual_bedtime, s.usual_wake, s.nudge_enabled) == (0.5, 8.5, False)


def test_settings_dialog_opens_centred_on_the_owls_screen():
    win = PetWindow(Log())
    d = SettingsDialog(Settings(), win)
    d.show()
    centre = win.screen().availableGeometry().center()
    assert (d.frameGeometry().center() - centre).manhattanLength() <= 4  # integer rounding
    d.close()


def test_owl_size_resizes_window_keeping_bottom_right(monkeypatch):
    monkeypatch.setattr(Log, "save", lambda self, path=None: None)  # don't touch the real log
    log = Log()
    win = PetWindow(log)
    assert win.owl.scale == 2  # fresh install opens at Medium
    br = win.geometry().bottomRight()
    win._set_owl_scale(1)
    assert log.settings.owl_scale == 1 and win.owl.sprite == 128
    assert win.size() == win.owl.size() and win.geometry().bottomRight() == br
    log.settings.owl_scale = 3  # as the Settings dialog does; applied on the next refresh
    win.refresh()
    assert win.owl.scale == 3 and not win.grab().isNull()


def test_owl_transition_frames_play_then_settle():
    log = Log()
    win = PetWindow(log)
    owl = win.owl
    owl._mood, owl._transition = "sleepy", []
    log.go_to_sleep(datetime.now() - timedelta(minutes=5))
    win.refresh()
    assert [m for m, _ in owl._transition] == ["sleepy", "blink"]
    for _ in range(8):  # 2 × 150 ms at 40 ms ticks
        owl._animate()
    assert owl._transition == [] and owl._mood == "asleep"


def test_opens_centred_unless_locked_and_lock_stops_dragging(monkeypatch):
    monkeypatch.setattr(Log, "save", lambda self, path=None: None)
    win = PetWindow(Log(settings=Settings(window_pos=[10, 10])))  # a spot saved but not locked
    centre = win.screen().availableGeometry().center()
    assert abs(win.geometry().center().x() - centre.x()) <= 1 and abs(win.geometry().center().y() - centre.y()) <= 1
    win.move(40, 50)
    win._toggle_lock()
    assert win.log.settings.position_locked and win.log.settings.window_pos == [40, 50]
    assert PetWindow(win.log).pos() == QPoint(40, 50)  # next launch opens at the locked spot
    win._drag = QPoint(0, 0)

    class Ev:
        def globalPosition(self):
            return QPointF(300, 300)
    win.mouseMoveEvent(Ev())
    assert win.pos() == QPoint(40, 50)
    win._toggle_lock()
    assert not win.log.settings.position_locked


@pytest.mark.parametrize("scale", [1, 2, 3])
def test_meter_is_exactly_as_wide_as_the_owl(scale):
    from somnowl.engine import read
    from somnowl.pet.owl import OwlWidget

    log = Log()
    log.add_drink(160, "coffee", datetime.now() - timedelta(hours=1))  # some hidden pressure in the meter
    owl = OwlWidget(scale=scale)
    owl.set_reading(read(log))
    img = QImage(owl.size(), QImage.Format_ARGB32_Premultiplied)
    img.fill(0)  # transparent, like the pet window; grab() would paint a background
    owl.render(img, renderFlags=QWidget.RenderFlag.DrawChildren)  # no window background
    row = owl.h - 40 * scale + 3 * scale  # plate outline row, above its drop shadow
    xs = [x for x in range(img.width()) if img.pixelColor(x, row).alpha() > 0]
    assert (xs[0], xs[-1] + 1 - xs[0]) == (owl.owl_x, owl.sprite) == (owl.owl_x, 128 * scale)
