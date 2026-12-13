from datetime import datetime

from somnowl.store import Log
from somnowl.summary import clock, week

NOW = datetime(2026, 12, 12, 20, 0)


def test_week_averages_bedtimes_across_midnight_and_counts_debt():
    log = Log()
    log.go_to_sleep(datetime(2026, 12, 10, 23, 0))
    log.wake_up(datetime(2026, 12, 11, 7, 0))  # 8 h
    log.go_to_sleep(datetime(2026, 12, 12, 1, 0))
    log.wake_up(datetime(2026, 12, 12, 7, 0))  # 6 h, the latest bedtime
    log.go_to_sleep(datetime(2026, 12, 11, 15, 0))  # a nap, not a night
    log.wake_up(datetime(2026, 12, 11, 16, 0))
    log.go_to_sleep(datetime(2026, 12, 1, 22, 0))  # too old
    log.wake_up(datetime(2026, 12, 2, 6, 0))
    w = week(log, NOW)
    assert w.nights == 2 and w.sleep_h == 14
    assert clock(w.avg_bed) == "00:00" and clock(w.avg_wake) == "07:00"
    assert w.debt_h == 2  # usual 8 h x 2 nights - 14 h
    assert w.latest_bed == datetime(2026, 12, 12, 1, 0)


def test_week_caffeine_per_day_and_after_two():
    log = Log()
    log.add_drink(80, "Espresso", datetime(2026, 12, 12, 9, 0))
    log.add_drink(100, "Club-Mate", datetime(2026, 12, 12, 14, 0))
    log.add_drink(50, "Tea", datetime(2026, 12, 6, 16, 0))
    log.add_drink(999, "old", datetime(2026, 12, 5, 16, 0))  # 7 days back: outside
    w = week(log, NOW)
    assert len(w.days) == 7 and w.days[-1] == NOW.date()
    assert w.mg[-1] == 180 and w.mg_late[-1] == 100
    assert w.mg[0] == 50 and w.mg_late[0] == 50 and sum(w.mg) == 230


def test_empty_week():
    w = week(Log(), NOW)
    assert w.nights == 0 and w.avg_bed is None and w.latest_bed is None and sum(w.mg) == 0
    assert clock(None) == "–"
