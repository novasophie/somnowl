from datetime import datetime, timedelta

from somnowl.engine import read
from somnowl.pet.curves import chart_key, plain_summary
from somnowl.store import Log

JARGON = ("process", "a.u.", "occupancy", "adenosine", "pressure", "gate")


def _ok(text):
    assert text and not any(j in text.lower() for j in JARGON), text
    assert 2 <= text.count(".") <= 4, text


def test_empty_log():
    text = plain_summary(read(Log(), datetime(2026, 12, 12, 10, 0)), empty=True)
    _ok(text)
    assert "haven't logged" in text and "ready to sleep around" in text


def test_no_caffeine_daytime():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 11, 23, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))
    text = plain_summary(read(log, datetime(2026, 12, 12, 10, 0)))
    _ok(text)
    assert "You feel wide awake" in text and "hiding" not in text and "caffeine" not in text


def test_caffeine_active_names_when_it_comes_back():
    now = datetime(2026, 12, 12, 16, 0)
    log = Log()
    log.add_drink(100, "Coffee", now - timedelta(minutes=30))
    r = read(log, now)
    text = plain_summary(r)
    _ok(text)
    assert "hiding" in text
    # the times are given as ensemble ranges, so the range is what has to show up
    assert r.clear_span[0].strftime("%H:%M") in text
    assert r.gate_span[0].strftime("%H:%M") in text


def test_ranges_are_explained_but_only_when_shown():
    now = datetime(2026, 12, 12, 16, 0)
    log = Log()
    log.add_drink(100, "Coffee", now - timedelta(minutes=30))
    ranged = plain_summary(read(log, now))
    assert "between" in ranged or "earliest" in ranged
    assert "no single time would be honest" in ranged
    # with the ensemble switched off there is no range, so nothing to explain
    plain = plain_summary(read(log, now, spans=False))
    assert "no single time would be honest" not in plain


def test_past_the_gate_says_bed():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 10, 23, 0))
    log.wake_up(datetime(2026, 12, 11, 7, 0))
    text = plain_summary(read(log, datetime(2026, 12, 12, 4, 0)))  # awake 21 h
    _ok(text)
    assert "ready to sleep right now" in text and "bed" in text


def test_asleep():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 12, 1, 0))
    text = plain_summary(read(log, datetime(2026, 12, 12, 3, 0)))
    _ok(text)
    assert text.startswith("You're asleep")


def test_chart_key_mentions_amber_only_with_caffeine():
    assert "amber" in chart_key(True) and "amber" not in chart_key(False)
    assert "blue line" in chart_key(False)
