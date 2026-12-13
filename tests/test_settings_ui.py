"""Settings dialog: the SCIENCE (EXPERIMENTAL) controls and the logged-schedule button, offscreen."""
import os
from datetime import datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTime
from PySide6.QtWidgets import QApplication

from somnowl.pet.settings import SettingsDialog
from somnowl.store import Log, Settings

app = QApplication.instance() or QApplication([])


def test_science_options_round_trip():
    s = Settings(caffeine_tolerance=0.3, skewed_circadian=True)
    d = SettingsDialog(s)
    assert (d.tolerance.value(), d.skewed.isChecked()) == (0.3, True)
    d.tolerance.setValue(0.6)
    d.skewed.setChecked(False)
    d.accept()
    assert (s.caffeine_tolerance, s.skewed_circadian) == (0.6, False)
    d = SettingsDialog(s)
    assert (d.tolerance.value(), d.skewed.isChecked()) == (0.6, False)


def _log_with_nights(n: int) -> Log:
    log = Log()
    day = datetime(2026, 12, 1, 0, 30)
    for i in range(n):
        log.go_to_sleep(day + timedelta(days=i))
        log.wake_up(day + timedelta(days=i, hours=8))
    return log


def test_suggest_fills_schedule_from_three_nights():
    d = SettingsDialog(Settings(), log=_log_with_nights(3))
    d.suggest.click()
    assert (d.bed.time(), d.wake.time()) == (QTime(0, 30), QTime(8, 30))


def test_suggest_with_too_few_nights_shows_hint():
    d = SettingsDialog(Settings(), log=_log_with_nights(2))
    d.suggest.click()
    assert d.bed.time() == QTime(23, 0)
    assert d.schedule_hint.text() == "Log at least 3 nights first."


def test_suggest_disabled_without_a_log():
    assert not SettingsDialog(Settings()).suggest.isEnabled()
