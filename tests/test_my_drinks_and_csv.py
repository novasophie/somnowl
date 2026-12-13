import json
from datetime import datetime

import pytest

from somnowl.store import Log

T = datetime(2026, 12, 12, 9, 0)


def test_my_drinks_round_trip_and_old_logs_load(tmp_path):
    p = tmp_path / "log.json"
    p.write_text('{"drinks": [], "sleeps": [], "settings": {"body_mass_kg": 70}}')
    log = Log.load(p)  # written before my_drinks existed
    assert log.settings.my_drinks == [] and log.broken is None
    log.settings.my_drinks = [["Oat flat white", 130], ["Yerba", 85.5]]
    log.save(p)
    assert Log.load(p).settings.my_drinks == [["Oat flat white", 130], ["Yerba", 85.5]]


@pytest.mark.parametrize("bad", ["nope", [["", 80]], [["x", 0]], [["x", "80"]], [["x", True]],
                                 [["x", 2000]], [["x"]], [[1, 80]]])
def test_bad_my_drinks_are_rejected(tmp_path, bad):
    p = tmp_path / "log.json"
    p.write_text(json.dumps({"drinks": [], "sleeps": [], "settings": {"my_drinks": bad}}))
    log = Log.load(p)
    assert log.broken is None and log.settings.my_drinks == []  # bad presets dropped, log kept


def test_export_csv_has_drink_and_sleep_sections(tmp_path):
    log = Log()
    log.add_drink(100, "Club-Mate (500 ml)", T.replace(hour=17))
    log.add_drink(80, "Espresso, double", T)  # comma gets quoted
    log.go_to_sleep(T.replace(day=11, hour=23))
    log.wake_up(T.replace(hour=7))
    log.go_to_sleep(T.replace(hour=23))  # still asleep
    p = tmp_path / "out.csv"
    log.export_csv(p)
    assert p.read_text(encoding="utf-8").splitlines() == [
        "time,label,mg",
        '2026-12-12T09:00:00,"Espresso, double",80',
        "2026-12-12T17:00:00,Club-Mate (500 ml),100",
        "",
        "start,end",
        "2026-12-11T23:00:00,2026-12-12T07:00:00",
        "2026-12-12T23:00:00,",
    ]
