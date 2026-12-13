"""Broken-log recovery, first-run onboarding and the empty-state bubble."""
import json
import os
from datetime import datetime

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QTime
from PySide6.QtWidgets import QApplication

from somnowl.engine import EMPTY, read
from somnowl.store import Log

app = QApplication.instance() or QApplication([])
TODAY = f"log.broken-{datetime.now():%Y-%m-%d}"


@pytest.mark.parametrize("text", ["{not json", "[1, 2]", '{"drinks": [{"time": "yesterday", "mg": 80}]}'])
def test_unreadable_log_is_renamed_not_deleted(tmp_path, text):
    p = tmp_path / "log.json"
    p.write_text(text)
    log = Log.load(p)
    assert log.broken == tmp_path / f"{TODAY}.json"
    assert log.broken.read_text() == text and not p.exists()
    assert log.drinks == [] and log.sleeps == []


def test_broken_name_is_numbered_when_taken(tmp_path):
    (tmp_path / f"{TODAY}.json").write_text("first")
    (tmp_path / f"{TODAY}-2.json").write_text("second")
    p = tmp_path / "log.json"
    p.write_text("{bad")
    assert Log.load(p).broken.name == f"{TODAY}-3.json"
    assert (tmp_path / f"{TODAY}.json").read_text() == "first"
    assert (tmp_path / f"{TODAY}-2.json").read_text() == "second"


def test_valid_log_is_untouched(tmp_path):
    p = tmp_path / "log.json"
    log = Log()
    log.add_drink(80, "Espresso")
    log.go_to_sleep()
    log.save(p)
    before = p.read_text()
    back = Log.load(p)
    assert back.broken is None and back.drinks == log.drinks
    assert p.read_text() == before and list(tmp_path.iterdir()) == [p]


def test_onboarding_writes_settings_and_saves(tmp_path):
    from somnowl.pet.onboarding import Onboarding
    p, log = tmp_path / "log.json", Log()
    dlg = Onboarding(log, p)
    dlg.bed.setTime(QTime(0, 30))
    dlg.wake.setTime(QTime(8, 0))
    dlg.next.click()
    dlg.mass.setValue(72)
    dlg.next.click()
    assert dlg.next.text() == "Start"
    dlg.next.click()
    s = json.loads(p.read_text())["settings"]
    assert (s["usual_bedtime"], s["usual_wake"], s["body_mass_kg"]) == (0.5, 8.0, 72)


def test_onboarding_rejects_bad_schedule_and_skip_saves_defaults(tmp_path):
    from somnowl.pet.onboarding import Onboarding
    p = tmp_path / "log.json"
    dlg = Onboarding(Log(), p)
    dlg.wake.setTime(QTime(0, 0))  # 1 h of sleep
    dlg.next.click()
    assert dlg.pages.currentIndex() == 0 and dlg.error.text() and not p.exists()
    dlg.back.click()  # Skip
    assert json.loads(p.read_text())["settings"]["usual_wake"] == 7.0


def test_empty_log_says_so_until_something_is_logged():
    now = datetime(2026, 12, 12, 15, 0)
    assert read(Log(), now).message == EMPTY
    log = Log()
    log.add_drink(80, "Espresso", now)
    assert read(log, now).message != EMPTY


def test_empty_log_still_says_go_to_bed_late_at_night():
    late = read(Log(), datetime(2026, 12, 12, 23, 30))
    assert late.state.drowsiness >= 0.75 and late.message != EMPTY
